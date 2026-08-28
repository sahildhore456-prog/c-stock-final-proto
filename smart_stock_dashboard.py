import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime
import requests
import io
import time

# =================================================
# PYSPARK / BIG DATA IMPORTS
# =================================================
from pyspark.sql import SparkSession
from pyspark.sql.functions import avg, max as spark_max, min as spark_min


# =================================================
# PAGE CONFIG
# =================================================
st.set_page_config(
    page_title="Smart Stock Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📈 Smart Stock Market Analysis Dashboard")

st.markdown("""
<style>
.metric-card {
    background: linear-gradient(135deg, #1e1e2e, #2a2a3e);
    border: 1px solid #3a3a5e;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
}

.price-up {
    color: #00d4aa;
    font-weight: bold;
}

.price-down {
    color: #ff4b6e;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


# =================================================
# FETCH NSE STOCKS
# =================================================
@st.cache_data(ttl=86400)
def fetch_all_nse_stocks():

    try:
        url = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.nseindia.com/market-data/live-equity-market",
        }

        session = requests.Session()
        session.headers.update(headers)

        session.get("https://www.nseindia.com", timeout=8)

        r = session.get(url, timeout=15)
        r.raise_for_status()

        df = pd.read_csv(io.BytesIO(r.content))
        df.columns = [c.strip().upper() for c in df.columns]

        for col in df.columns:
            if "SERIES" in col:
                df = df[df[col].str.strip() == "EQ"]
                break

        symbol_col = "SYMBOL"

        if "NAME OF COMPANY" in df.columns:
            name_col = "NAME OF COMPANY"
        else:
            name_col = df.columns[1]

        df = df[[symbol_col, name_col]].dropna()

        df[symbol_col] = df[symbol_col].astype(str).str.strip()
        df[name_col] = df[name_col].astype(str).str.strip()

        stock_dict = {}

        for _, row in df.iterrows():

            sym = row[symbol_col]
            name = row[name_col]

            label = f"{name} [{sym}]"

            stock_dict[label] = f"{sym}.NS"

        return stock_dict, len(stock_dict), "live"

    except Exception:

        fallback = {
            "Reliance Industries [RELIANCE]": "RELIANCE.NS",
            "TCS [TCS]": "TCS.NS",
            "HDFC Bank [HDFCBANK]": "HDFCBANK.NS",
            "Infosys [INFY]": "INFY.NS",
            "ICICI Bank [ICICIBANK]": "ICICIBANK.NS",
            "ITC [ITC]": "ITC.NS",
            "Larsen & Toubro [LT]": "LT.NS",
            "SBI [SBIN]": "SBIN.NS",
            "Axis Bank [AXISBANK]": "AXISBANK.NS",
            "Wipro [WIPRO]": "WIPRO.NS",
            "Adani Enterprises [ADANIENT]": "ADANIENT.NS",
            "Adani Ports [ADANIPORTS]": "ADANIPORTS.NS",
            "Asian Paints [ASIANPAINT]": "ASIANPAINT.NS",
            "Bajaj Finance [BAJFINANCE]": "BAJFINANCE.NS",
            "Bharti Airtel [BHARTIARTL]": "BHARTIARTL.NS",
            "HCL Technologies [HCLTECH]": "HCLTECH.NS",
            "Hindustan Unilever [HINDUNILVR]": "HINDUNILVR.NS",
            "Kotak Mahindra Bank [KOTAKBANK]": "KOTAKBANK.NS",
            "Maruti Suzuki [MARUTI]": "MARUTI.NS",
            "NTPC [NTPC]": "NTPC.NS",
            "ONGC [ONGC]": "ONGC.NS",
            "Power Grid [POWERGRID]": "POWERGRID.NS",
            "Sun Pharma [SUNPHARMA]": "SUNPHARMA.NS",
            "Tata Motors [TATAMOTORS]": "TATAMOTORS.NS",
            "Tata Steel [TATASTEEL]": "TATASTEEL.NS",
            "Titan [TITAN]": "TITAN.NS",
            "Tata Power [TATAPOWER]": "TATAPOWER.NS",
            "Zomato [ZOMATO]": "ZOMATO.NS",
            "HAL [HAL]": "HAL.NS",
            "BEL [BEL]": "BEL.NS",
            "IRFC [IRFC]": "IRFC.NS",
            "Coal India [COALINDIA]": "COALINDIA.NS",
            "JSW Steel [JSWSTEEL]": "JSWSTEEL.NS",
            "Cipla [CIPLA]": "CIPLA.NS",
            "Lupin [LUPIN]": "LUPIN.NS",
            "Dr Reddys [DRREDDY]": "DRREDDY.NS",
            "Divis Labs [DIVISLAB]": "DIVISLAB.NS",
            "Ambuja Cements [AMBUJACEM]": "AMBUJACEM.NS",
            "ACC [ACC]": "ACC.NS",
            "Grasim [GRASIM]": "GRASIM.NS",
            "UltraTech Cement [ULTRACEMCO]": "ULTRACEMCO.NS",
            "Siemens [SIEMENS]": "SIEMENS.NS",
            "BSE Ltd [BSE]": "BSE.NS"
        }

        return fallback, len(fallback), "fallback"


# =================================================
# LOAD STOCK UNIVERSE
# =================================================
with st.spinner("🔄 Loading NSE stock universe..."):
    ALL_STOCKS, stock_count, source = fetch_all_nse_stocks()


PERIOD_MAP = {
    "1 Week": ("7d", "1d"),
    "1 Month": ("1mo", "1d"),
    "3 Months": ("3mo", "1d"),
    "6 Months": ("6mo", "1d"),
    "1 Year": ("1y", "1d"),
    "5 Years": ("5y", "1wk"),
}


# =================================================
# HELPER FUNCTIONS
# =================================================
@st.cache_data(ttl=60)
def load_data(ticker, period, interval):

    df = yf.download(
        ticker,
        period=period,
        interval=interval,
        progress=False,
        threads=False
    )

    df = df.dropna()

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    return df


@st.cache_data(ttl=30)
def get_live_price(ticker):

    try:
        info = yf.Ticker(ticker).fast_info

        price = info.last_price
        prev = info.previous_close

        change = price - prev
        pct = (change / prev) * 100

        return round(price, 2), round(change, 2), round(pct, 2)

    except:
        return None, None, None


@st.cache_data(ttl=300)
def get_stock_info(ticker):

    try:
        return yf.Ticker(ticker).info
    except:
        return {}


@st.cache_data(ttl=300)
def get_news(ticker):

    try:
        news = yf.Ticker(ticker).news
        return news[:8] if news else []

    except:
        return []


# =================================================
# TECHNICAL INDICATORS
# =================================================
def compute_rsi(series, period=14):

    delta = series.diff()

    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()

    rs = gain / loss

    return 100 - (100 / (1 + rs))


def compute_macd(series, fast=12, slow=26, signal=9):

    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()

    macd = ema_fast - ema_slow
    sig = macd.ewm(span=signal, adjust=False).mean()

    return macd, sig, macd - sig


def compute_bollinger(series, window=20):

    ma = series.rolling(window).mean()
    std = series.rolling(window).std()

    return ma + 2 * std, ma, ma - 2 * std


def predict_next(df):

    from sklearn.linear_model import LinearRegression

    df = df.copy()

    df["Day"] = np.arange(len(df))

    model = LinearRegression()

    close = df["Close"].values.ravel()

    model.fit(df[["Day"]], close)

    prediction = model.predict([[len(df) + 1]])[0]

    return round(float(prediction), 2)


def ai_recommendation(close, ma20, ma50, rsi_val):

    scores = []

    if close > ma20 and ma20 > ma50:
        scores.append(1)

    elif close < ma20 and ma20 < ma50:
        scores.append(-1)

    else:
        scores.append(0)

    if rsi_val < 30:
        scores.append(1)

    elif rsi_val > 70:
        scores.append(-1)

    else:
        scores.append(0)

    score = sum(scores)

    if score >= 1:
        return "BUY 🟢", "Bullish signal based on Moving Average and RSI."

    elif score <= -1:
        return "SELL 🔴", "Bearish signal based on Moving Average and RSI."

    else:
        return "HOLD 🟡", "Mixed market signals."


# =================================================
# PYSPARK BIG DATA PROCESSING
# =================================================
def spark_stock_processing(data):

    try:

        # Create local Spark session
        spark = SparkSession.builder \
            .appName("SmartStockBigDataAnalysis") \
            .master("local[*]") \
            .getOrCreate()

        # Reset index so Date becomes a column
        pandas_data = data.reset_index().copy()

        # Convert Pandas -> Spark DataFrame
        spark_df = spark.createDataFrame(pandas_data)

        # Remove null values
        spark_df = spark_df.dropna()

        # Select required columns
        processed_df = spark_df.select(
            "Date",
            "Open",
            "High",
            "Low",
            "Close",
            "Volume"
        )

        # Spark aggregations
        summary_df = processed_df.agg(
            avg("Close").alias("Average_Close"),
            spark_max("High").alias("Highest_Price"),
            spark_min("Low").alias("Lowest_Price"),
            avg("Volume").alias("Average_Volume")
        )

        # Convert Spark -> Pandas
        processed_pandas = processed_df.toPandas()
        summary_pandas = summary_df.toPandas()

        # Stop Spark
        spark.stop()

        return processed_pandas, summary_pandas

    except Exception as e:

        return pd.DataFrame(), pd.DataFrame()


# =================================================
# SIDEBAR
# =================================================
with st.sidebar:

    st.title("📊 Smart Dashboard")

    if source == "live":
        st.success(f"🟢 NSE Live — {stock_count:,} Stocks")
    else:
        st.warning(f"🟡 Fallback — {stock_count:,} Stocks")

    st.markdown("---")

    search_mode = st.radio(
        "Selection Mode",
        [
            "🔍 Search NSE Companies",
            "✏️ Manual Ticker"
        ]
    )

    if search_mode == "🔍 Search NSE Companies":

        search_query = st.text_input(
            "Search Company",
            placeholder="Tata, INFY, Bank..."
        )

        if search_query.strip():

            q = search_query.strip().lower()

            filtered = {
                k: v for k, v in ALL_STOCKS.items()
                if q in k.lower()
            }

        else:
            filtered = ALL_STOCKS

        if not filtered:
            filtered = ALL_STOCKS

        stock_label = st.selectbox(
            "Select Stock",
            list(filtered.keys())
        )

        ticker = filtered[stock_label]
        stock_name = stock_label

    else:

        ticker = st.text_input(
            "Enter Ticker",
            value="INFY.NS"
        ).strip().upper()

        stock_name = ticker

    st.markdown("---")

    period_label = st.selectbox(
        "Time Period",
        list(PERIOD_MAP.keys()),
        index=3
    )

    period, interval = PERIOD_MAP[period_label]

    st.markdown("### Technical Indicators")

    show_ma = st.checkbox("MA20 / MA50", value=True)
    show_bb = st.checkbox("Bollinger Bands")
    show_rsi = st.checkbox("RSI", value=True)
    show_macd = st.checkbox("MACD")
    show_volume = st.checkbox("Volume", value=True)

    st.markdown("---")

    st.markdown("### Portfolio")

    portfolio_stocks = st.multiselect(
        "Compare Stocks",
        options=list(ALL_STOCKS.keys()),
        default=list(ALL_STOCKS.keys())[:3]
    )


# =================================================
# LOAD MAIN DATA
# =================================================
data = load_data(ticker, period, interval)

if data.empty:

    st.error(f"❌ No data found for {ticker}")
    st.stop()


# =================================================
# ADD TECHNICAL INDICATORS
# =================================================
close_s = data["Close"].squeeze()

data["MA20"] = close_s.rolling(20).mean()
data["MA50"] = close_s.rolling(50).mean()

data["RSI"] = compute_rsi(close_s)

data["MACD"], data["Signal"], data["Hist"] = compute_macd(close_s)

data["BB_upper"], data["BB_mid"], data["BB_lower"] = \
    compute_bollinger(close_s)


# =================================================
# LIVE PRICE HEADER
# =================================================
price, change, pct = get_live_price(ticker)

info = get_stock_info(ticker)

display_name = info.get("longName", stock_name)

st.markdown(f"## {display_name}")

col1, col2, col3, col4, col5 = st.columns(5)

if price:

    with col1:
        st.metric("Live Price", f"₹{price:,.2f}", f"{pct:.2f}%")

    with col2:
        market_cap = info.get("marketCap")
        st.metric(
            "Market Cap",
            f"₹{market_cap / 1e9:.1f}B" if market_cap else "—"
        )

    with col3:
        st.metric(
            "52W High",
            f"₹{info.get('fiftyTwoWeekHigh', '—')}"
        )

    with col4:
        st.metric(
            "52W Low",
            f"₹{info.get('fiftyTwoWeekLow', '—')}"
        )

    with col5:
        st.metric(
            "P/E Ratio",
            f"{info.get('trailingPE', '—')}"
        )


st.markdown("---")


# =================================================
# PYSPARK PROCESSING
# =================================================
with st.spinner("⚡ Processing stock data using PySpark..."):

    spark_data, spark_summary = spark_stock_processing(data)


# =================================================
# TABS
# =================================================
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📈 Chart & Analysis",
    "🔥 Market Movers",
    "🌍 Sector View",
    "💼 Portfolio",
    "📰 News",
    "🗄️ Big Data"
])


# =================================================
# TAB 1 - CHART & ANALYSIS
# =================================================
with tab1:

    rows = 1
    row_heights = [0.60]
    subplot_titles = ["Price"]

    if show_volume:
        rows += 1
        row_heights.append(0.13)
        subplot_titles.append("Volume")

    if show_rsi:
        rows += 1
        row_heights.append(0.13)
        subplot_titles.append("RSI")

    if show_macd:
        rows += 1
        row_heights.append(0.14)
        subplot_titles.append("MACD")

    fig = make_subplots(
        rows=rows,
        cols=1,
        shared_xaxes=True,
        row_heights=row_heights,
        vertical_spacing=0.04,
        subplot_titles=subplot_titles
    )

    fig.add_trace(

        go.Candlestick(
            x=data.index,
            open=data["Open"].squeeze(),
            high=data["High"].squeeze(),
            low=data["Low"].squeeze(),
            close=data["Close"].squeeze(),
            name="Price"
        ),

        row=1,
        col=1
    )

    if show_ma:

        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["MA20"],
                name="MA20"
            ),
            row=1,
            col=1
        )

        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["MA50"],
                name="MA50"
            ),
            row=1,
            col=1
        )

    if show_bb:

        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["BB_upper"],
                name="BB Upper"
            ),
            row=1,
            col=1
        )

        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["BB_lower"],
                name="BB Lower"
            ),
            row=1,
            col=1
        )

    current_row = 2

    if show_volume:

        fig.add_trace(
            go.Bar(
                x=data.index,
                y=data["Volume"].squeeze(),
                name="Volume"
            ),
            row=current_row,
            col=1
        )

        current_row += 1

    if show_rsi:

        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["RSI"],
                name="RSI"
            ),
            row=current_row,
            col=1
        )

        fig.add_hline(
            y=70,
            line_dash="dot",
            row=current_row,
            col=1
        )

        fig.add_hline(
            y=30,
            line_dash="dot",
            row=current_row,
            col=1
        )

        current_row += 1

    if show_macd:

        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["MACD"],
                name="MACD"
            ),
            row=current_row,
            col=1
        )

        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["Signal"],
                name="Signal"
            ),
            row=current_row,
            col=1
        )

    fig.update_layout(
        height=650,
        template="plotly_dark",
        xaxis_rangeslider_visible=False
    )

    st.plotly_chart(fig, use_container_width=True)

    c1, c2, c3 = st.columns(3)

    with c1:

        st.markdown("### 🤖 AI Recommendation")

        latest = data.dropna().iloc[-1]

        c = float(latest["Close"])
        m20 = float(latest["MA20"])
        m50 = float(latest["MA50"])

        rsi_value = float(latest["RSI"])

        rec, reason = ai_recommendation(
            c,
            m20,
            m50,
            rsi_value
        )

        st.markdown(f"## {rec}")
        st.caption(reason)

    with c2:

        st.markdown("### 📈 Price Prediction")

        pred_price = predict_next(
            data.dropna(subset=["Close"])
        )

        st.metric(
            "Next Day Estimate",
            f"₹{pred_price:,.2f}"
        )

        st.caption("Linear Regression estimate only.")

    with c3:

        st.markdown("### 📊 Quick Stats")

        returns = close_s.pct_change().dropna()

        volatility = returns.std() * np.sqrt(252) * 100

        total_return = (
            (close_s.iloc[-1] - close_s.iloc[0])
            / close_s.iloc[0]
        ) * 100

        st.metric("Period Return", f"{total_return:.2f}%")
        st.metric("Volatility", f"{volatility:.2f}%")

    csv = data.to_csv().encode("utf-8")

    st.download_button(
        "📥 Download CSV",
        csv,
        f"{ticker}_data.csv",
        "text/csv"
    )


# =================================================
# TAB 2 - MARKET MOVERS
# =================================================
with tab2:

    st.subheader("🔥 Market Movers")

    st.info(
        "Market movers are calculated from recent stock price changes."
    )

    scan_stocks = dict(
        list(ALL_STOCKS.items())[:30]
    )

    results = []

    if st.button("🔄 Scan Market Movers"):

        with st.spinner("Scanning stocks..."):

            for label, tick in scan_stocks.items():

                try:

                    df = yf.download(
                        tick,
                        period="5d",
                        progress=False,
                        threads=False
                    )

                    if isinstance(df.columns, pd.MultiIndex):
                        df.columns = df.columns.get_level_values(0)

                    if len(df) >= 2:

                        close = df["Close"].squeeze()

                        change_percent = (
                            (close.iloc[-1] - close.iloc[-2])
                            / close.iloc[-2]
                        ) * 100

                        results.append({
                            "Company": label,
                            "Symbol": tick,
                            "Change %": round(
                                float(change_percent),
                                2
                            )
                        })

                except:
                    continue

        if results:

            movers = pd.DataFrame(results)

            movers = movers.sort_values(
                "Change %",
                ascending=False
            )

            col_gain, col_loss = st.columns(2)

            with col_gain:

                st.markdown("### 🟢 Top Gainers")

                st.dataframe(
                    movers.head(10),
                    use_container_width=True,
                    hide_index=True
                )

            with col_loss:

                st.markdown("### 🔴 Top Losers")

                st.dataframe(
                    movers.tail(10).iloc[::-1],
                    use_container_width=True,
                    hide_index=True
                )


# =================================================
# TAB 3 - SECTOR VIEW
# =================================================
with tab3:

    st.subheader("🌍 Sector-wise Performance")

    st.info(
        "Sector information is obtained from available stock metadata."
    )

    sector_data = []

    for label, tick in list(ALL_STOCKS.items())[:20]:

        try:

            stock_info = yf.Ticker(tick).info

            sector = stock_info.get(
                "sector",
                "Other"
            )

            df = yf.download(
                tick,
                period="5d",
                progress=False,
                threads=False
            )

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            if len(df) >= 2:

                close = df["Close"].squeeze()

                change_percent = (
                    (close.iloc[-1] - close.iloc[-2])
                    / close.iloc[-2]
                ) * 100

                sector_data.append({
                    "Sector": sector,
                    "Change": float(change_percent)
                })

        except:
            continue

    if sector_data:

        sector_df = pd.DataFrame(sector_data)

        sector_avg = sector_df.groupby(
            "Sector"
        )["Change"].mean().reset_index()

        sector_avg = sector_avg.sort_values(
            "Change"
        )

        fig_sector = go.Figure(
            go.Bar(
                x=sector_avg["Change"],
                y=sector_avg["Sector"],
                orientation="h"
            )
        )

        st.plotly_chart(
            fig_sector,
            use_container_width=True
        )


# =================================================
# TAB 4 - PORTFOLIO
# =================================================
with tab4:

    st.subheader("💼 Portfolio Comparison")

    if not portfolio_stocks:

        st.info(
            "Select stocks from the sidebar."
        )

    else:

        fig_portfolio = go.Figure()

        summary = []

        for label in portfolio_stocks:

            tick = ALL_STOCKS.get(label)

            if not tick:
                continue

            try:

                df = yf.download(
                    tick,
                    period=period,
                    interval=interval,
                    progress=False,
                    threads=False
                )

                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)

                if df.empty:
                    continue

                series = df["Close"].squeeze()

                normalized = (
                    series / series.iloc[0]
                ) * 100

                symbol = tick.replace(".NS", "")

                fig_portfolio.add_trace(
                    go.Scatter(
                        x=series.index,
                        y=normalized,
                        name=symbol
                    )
                )

                portfolio_return = (
                    (series.iloc[-1] - series.iloc[0])
                    / series.iloc[0]
                ) * 100

                summary.append({
                    "Symbol": symbol,
                    "Current Price": round(
                        float(series.iloc[-1]),
                        2
                    ),
                    "Return %": round(
                        float(portfolio_return),
                        2
                    )
                })

            except:
                continue

        fig_portfolio.update_layout(
            title="Normalized Portfolio Performance (Base = 100)",
            template="plotly_dark",
            height=450
        )

        st.plotly_chart(
            fig_portfolio,
            use_container_width=True
        )

        if summary:

            st.dataframe(
                pd.DataFrame(summary),
                use_container_width=True,
                hide_index=True
            )


# =================================================
# TAB 5 - NEWS
# =================================================
with tab5:

    st.subheader(
        f"📰 Latest News — {display_name}"
    )

    with st.spinner("Fetching news..."):
        news = get_news(ticker)

    if not news:

        st.info("No recent news found.")

    else:

        for article in news:

            title = article.get(
                "title",
                "No title"
            )

            publisher = article.get(
                "publisher",
                "Unknown"
            )

            st.markdown(f"### {title}")
            st.caption(f"🗞️ {publisher}")

            st.markdown("---")


# =================================================
# TAB 6 - BIG DATA / PYSPARK
# =================================================
with tab6:

    st.subheader(
        "🗄️ Big Data Analysis using PySpark"
    )

    st.success(
        "⚡ Stock data processed using Apache Spark"
    )

    st.markdown("""
### Big Data Pipeline

**Yahoo Finance / NSE Data**
⬇️  
**PySpark Data Processing**
⬇️  
**Data Cleaning**
⬇️  
**Aggregation**
⬇️  
**Streamlit Visualization**
""")

    if not spark_data.empty:

        st.markdown("### 📋 Processed Data")

        st.dataframe(
            spark_data,
            use_container_width=True,
            hide_index=True
        )

    if not spark_summary.empty:

        st.markdown("### 📊 PySpark Aggregated Results")

        c1, c2, c3, c4 = st.columns(4)

        with c1:

            st.metric(
                "Average Close",
                f"₹{spark_summary['Average_Close'].iloc[0]:,.2f}"
            )

        with c2:

            st.metric(
                "Highest Price",
                f"₹{spark_summary['Highest_Price'].iloc[0]:,.2f}"
            )

        with c3:

            st.metric(
                "Lowest Price",
                f"₹{spark_summary['Lowest_Price'].iloc[0]:,.2f}"
            )

        with c4:

            st.metric(
                "Average Volume",
                f"{spark_summary['Average_Volume'].iloc[0]:,.0f}"
            )

    st.markdown("---")

    st.info("""
    Technologies Used:

    • Apache Spark – Big Data Processing  
    • PySpark – Distributed Data Processing API  
    • Pandas – Data Analysis  
    • Streamlit – Interactive Dashboard  
    • Plotly – Visualization  
    • Yahoo Finance – Stock Market Data  
    • Scikit-learn – Price Prediction  
    • GitHub – Version Control
    """)


# =================================================
# FOOTER
# =================================================
st.markdown("""
<div style='text-align:center;color:gray;margin-top:40px;'>
⚠️ For educational purposes only. Not financial advice.<br>
📊 Smart Stock Market Analysis Dashboard
</div>
""", unsafe_allow_html=True)
