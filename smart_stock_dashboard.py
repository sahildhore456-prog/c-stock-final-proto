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

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Smart Stock Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #1e1e2e, #2a2a3e);
        border: 1px solid #3a3a5e;
        border-radius: 12px;
        padding: 16px;
        text-align: center;
    }
    .price-up { color: #00d4aa; font-weight: bold; }
    .price-down { color: #ff4b6e; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# ================================================
# FETCH ALL NSE LISTED COMPANIES (LIVE FROM NSE)
# ================================================
@st.cache_data(ttl=86400)  # refresh once per day
def fetch_all_nse_stocks():
    """
    Downloads the official NSE equity list (EQUITY_L.csv) from NSE archives.
    Returns a dict: { "Company Name  [SYMBOL]": "SYMBOL.NS" }
    Falls back to a curated list if the download fails.
    """
    try:
        url = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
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

        # Keep only EQ series
        for col in df.columns:
            if "SERIES" in col:
                df = df[df[col].str.strip() == "EQ"]
                break

        symbol_col = "SYMBOL"
        name_col   = "NAME OF COMPANY" if "NAME OF COMPANY" in df.columns else df.columns[1]

        df = df[[symbol_col, name_col]].dropna()
        df[symbol_col] = df[symbol_col].str.strip()
        df[name_col]   = df[name_col].str.strip()

        stock_dict = {}
        for _, row in df.iterrows():
            sym   = row[symbol_col]
            name  = row[name_col]
            label = f"{name}  [{sym}]"
            stock_dict[label] = f"{sym}.NS"

        return stock_dict, len(stock_dict), "live"

    except Exception as e:
        fallback = {
            "Reliance Industries  [RELIANCE]": "RELIANCE.NS",
            "TCS  [TCS]": "TCS.NS",
            "HDFC Bank  [HDFCBANK]": "HDFCBANK.NS",
            "Infosys  [INFY]": "INFY.NS",
            "ICICI Bank  [ICICIBANK]": "ICICIBANK.NS",
            "ITC  [ITC]": "ITC.NS",
            "Larsen & Toubro  [LT]": "LT.NS",
            "SBI  [SBIN]": "SBIN.NS",
            "Axis Bank  [AXISBANK]": "AXISBANK.NS",
            "Wipro  [WIPRO]": "WIPRO.NS",
            "Adani Enterprises  [ADANIENT]": "ADANIENT.NS",
            "Adani Ports  [ADANIPORTS]": "ADANIPORTS.NS",
            "Asian Paints  [ASIANPAINT]": "ASIANPAINT.NS",
            "Bajaj Finance  [BAJFINANCE]": "BAJFINANCE.NS",
            "Bharti Airtel  [BHARTIARTL]": "BHARTIARTL.NS",
            "HCL Technologies  [HCLTECH]": "HCLTECH.NS",
            "Hindustan Unilever  [HINDUNILVR]": "HINDUNILVR.NS",
            "Kotak Mahindra Bank  [KOTAKBANK]": "KOTAKBANK.NS",
            "Maruti Suzuki  [MARUTI]": "MARUTI.NS",
            "Nestle India  [NESTLEIND]": "NESTLEIND.NS",
            "NTPC  [NTPC]": "NTPC.NS",
            "Oil & Natural Gas  [ONGC]": "ONGC.NS",
            "Power Grid  [POWERGRID]": "POWERGRID.NS",
            "Sun Pharma  [SUNPHARMA]": "SUNPHARMA.NS",
            "Tata Motors  [TATAMOTORS]": "TATAMOTORS.NS",
            "Tata Steel  [TATASTEEL]": "TATASTEEL.NS",
            "Tech Mahindra  [TECHM]": "TECHM.NS",
            "Titan Company  [TITAN]": "TITAN.NS",
            "UltraTech Cement  [ULTRACEMCO]": "ULTRACEMCO.NS",
            "UPL  [UPL]": "UPL.NS",
            "Zomato  [ZOMATO]": "ZOMATO.NS",
            "Paytm  [PAYTM]": "PAYTM.NS",
            "Nykaa  [NYKAA]": "NYKAA.NS",
            "Delhivery  [DELHIVERY]": "DELHIVERY.NS",
            "HAL  [HAL]": "HAL.NS",
            "BEL  [BEL]": "BEL.NS",
            "IRFC  [IRFC]": "IRFC.NS",
            "PFC  [PFC]": "PFC.NS",
            "REC  [RECLTD]": "RECLTD.NS",
            "LIC  [LICI]": "LICI.NS",
            "Coal India  [COALINDIA]": "COALINDIA.NS",
            "Vedanta  [VEDL]": "VEDL.NS",
            "Hindalco  [HINDALCO]": "HINDALCO.NS",
            "JSW Steel  [JSWSTEEL]": "JSWSTEEL.NS",
            "Cipla  [CIPLA]": "CIPLA.NS",
            "Lupin  [LUPIN]": "LUPIN.NS",
            "Dr Reddys  [DRREDDY]": "DRREDDY.NS",
            "Apollo Hospitals  [APOLLOHOSP]": "APOLLOHOSP.NS",
            "DLF  [DLF]": "DLF.NS",
            "Persistent Systems  [PERSISTENT]": "PERSISTENT.NS",
            "LTIMindtree  [LTIM]": "LTIM.NS",
            "Coforge  [COFORGE]": "COFORGE.NS",
            "Tata Elxsi  [TATAELXSI]": "TATAELXSI.NS",
            "Polycab  [POLYCAB]": "POLYCAB.NS",
            "Dixon Technologies  [DIXON]": "DIXON.NS",
            "Pidilite  [PIDILITIND]": "PIDILITIND.NS",
            "Havells  [HAVELLS]": "HAVELLS.NS",
            "Godrej Consumer  [GODREJCP]": "GODREJCP.NS",
            "Marico  [MARICO]": "MARICO.NS",
            "Dabur  [DABUR]": "DABUR.NS",
            "Colgate  [COLPAL]": "COLPAL.NS",
            "Page Industries  [PAGEIND]": "PAGEIND.NS",
            "SRF  [SRF]": "SRF.NS",
            "Shree Cement  [SHREECEM]": "SHREECEM.NS",
            "Grasim  [GRASIM]": "GRASIM.NS",
            "ACC  [ACC]": "ACC.NS",
            "Ambuja Cements  [AMBUJACEM]": "AMBUJACEM.NS",
            "Mphasis  [MPHASIS]": "MPHASIS.NS",
            "KPIT Technologies  [KPITTECH]": "KPITTECH.NS",
            "Siemens  [SIEMENS]": "SIEMENS.NS",
            "ABB India  [ABB]": "ABB.NS",
            "Cummins India  [CUMMINSIND]": "CUMMINSIND.NS",
            "NMDC  [NMDC]": "NMDC.NS",
            "IndiGo  [INDIGO]": "INDIGO.NS",
            "HDFC Life  [HDFCLIFE]": "HDFCLIFE.NS",
            "SBI Life  [SBILIFE]": "SBILIFE.NS",
            "Angel One  [ANGELONE]": "ANGELONE.NS",
            "BSE Ltd  [BSE]": "BSE.NS",
            "Mankind Pharma  [MANKIND]": "MANKIND.NS",
            "Tata Consumer  [TATACONSUM]": "TATACONSUM.NS",
            "Tata Power  [TATAPOWER]": "TATAPOWER.NS",
            "Oberoi Realty  [OBEROIRLTY]": "OBEROIRLTY.NS",
            "Godrej Properties  [GODREJPROP]": "GODREJPROP.NS",
            "Prestige Estates  [PRESTIGE]": "PRESTIGE.NS",
            "Divi's Labs  [DIVISLAB]": "DIVISLAB.NS",
            "Biocon  [BIOCON]": "BIOCON.NS",
            "Torrent Pharma  [TORNTPHARM]": "TORNTPHARM.NS",
            "Alkem  [ALKEM]": "ALKEM.NS",
            "PI Industries  [PIIND]": "PIIND.NS",
            "Muthoot Finance  [MUTHOOTFIN]": "MUTHOOTFIN.NS",
            "Crompton Greaves  [CROMPTON]": "CROMPTON.NS",
            "Fortis Healthcare  [FORTIS]": "FORTIS.NS",
            "Max Healthcare  [MAXHEALTH]": "MAXHEALTH.NS",
            "Nuvoco Vistas  [NUVOCO]": "NUVOCO.NS",
            "Bajaj Electricals  [BAJAJELEC]": "BAJAJELEC.NS",
            "Kaynes Technology  [KAYNES]": "KAYNES.NS",
            "Happiest Minds  [HAPPSTMNDS]": "HAPPSTMNDS.NS",
            "Zensar  [ZENSARTECH]": "ZENSARTECH.NS",
            "Ircon  [IRCON]": "IRCON.NS",
            "Bharat Forge  [BHARATFORG]": "BHARATFORG.NS",
            "Voltas  [VOLTAS]": "VOLTAS.NS",
            "Emami  [EMAMILTD]": "EMAMILTD.NS",
        }
        return fallback, len(fallback), f"fallback (NSE unreachable)"


# ================================================
# LOAD STOCK UNIVERSE
# ================================================
with st.spinner("🔄 Loading NSE stock universe..."):
    ALL_STOCKS, stock_count, source = fetch_all_nse_stocks()

PERIOD_MAP = {
    "1 Week":   ("7d",  "1d"),
    "1 Month":  ("1mo", "1d"),
    "3 Months": ("3mo", "1d"),
    "6 Months": ("6mo", "1d"),
    "1 Year":   ("1y",  "1d"),
    "5 Years":  ("5y",  "1wk"),
}

# ================================================
# HELPER FUNCTIONS
# ================================================
@st.cache_data(ttl=60)
def load_data(ticker, period, interval):
    df = yf.download(ticker, period=period, interval=interval, progress=False, threads=False)
    df = df.dropna()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

@st.cache_data(ttl=30)
def get_live_price(ticker):
    try:
        info = yf.Ticker(ticker).fast_info
        price = info.last_price
        prev  = info.previous_close
        chg   = price - prev
        pct   = (chg / prev) * 100
        return round(price, 2), round(chg, 2), round(pct, 2)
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

def compute_rsi(series, period=14):
    delta = series.diff()
    gain  = delta.clip(lower=0).rolling(period).mean()
    loss  = (-delta.clip(upper=0)).rolling(period).mean()
    rs    = gain / loss
    return 100 - (100 / (1 + rs))

def compute_macd(series, fast=12, slow=26, signal=9):
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd     = ema_fast - ema_slow
    sig      = macd.ewm(span=signal, adjust=False).mean()
    return macd, sig, macd - sig

def compute_bollinger(series, window=20):
    ma  = series.rolling(window).mean()
    std = series.rolling(window).std()
    return ma + 2 * std, ma, ma - 2 * std

def predict_next(df):
    df = df.copy()
    df['Day'] = np.arange(len(df))
    from sklearn.linear_model import LinearRegression
    m     = LinearRegression()
    close = df['Close'].values.ravel()
    m.fit(df[['Day']], close)
    return round(float(m.predict([[len(df) + 1]])[0]), 2)

def ai_recommendation(close, ma20, ma50, rsi_val):
    s = []
    if   close > ma20 and ma20 > ma50: s.append(1)
    elif close < ma20 and ma20 < ma50: s.append(-1)
    else: s.append(0)
    if   rsi_val < 30: s.append(1)
    elif rsi_val > 70: s.append(-1)
    else: s.append(0)
    score = sum(s)
    if   score >= 1:  return "BUY 🟢",  "Bullish: price above MAs, RSI supports upside."
    elif score <= -1: return "SELL 🔴", "Bearish: price below MAs or RSI overbought."
    else:             return "HOLD 🟡", "Mixed signals — no strong directional bias."

# ================================================
# SIDEBAR
# ================================================
with st.sidebar:
    st.title("📊 Smart Dashboard")

    badge = "🟢 NSE Live" if source == "live" else "🟡 Fallback"
    badge_color = "#00d4aa" if source == "live" else "#f7b731"
    st.markdown(
        f"<span style='background:{badge_color};color:#000;padding:3px 8px;"
        f"border-radius:6px;font-size:12px;font-weight:bold;'>"
        f"{badge} — {stock_count:,} stocks</span>",
        unsafe_allow_html=True
    )
    st.markdown("---")

    # ---- Stock selector ----
    search_mode = st.radio("Selection Mode", ["🔍 Search NSE Companies", "✏️ Manual Ticker"])

    if search_mode == "🔍 Search NSE Companies":
        search_query = st.text_input(
            "Search by company name or symbol",
            placeholder="e.g.  Tata, INFY, Bank, Pharma…"
        )
        if search_query.strip():
            q        = search_query.strip().lower()
            filtered = {k: v for k, v in ALL_STOCKS.items() if q in k.lower()}
        else:
            filtered = ALL_STOCKS

        if not filtered:
            st.warning("No matches found — showing all stocks.")
            filtered = ALL_STOCKS

        stock_label = st.selectbox(
            f"Select stock  ({len(filtered):,} matches)",
            list(filtered.keys())
        )
        ticker     = filtered[stock_label]
        stock_name = stock_label
    else:
        custom_ticker = st.text_input(
            "Enter Ticker  (e.g. ZOMATO.NS, AAPL, BTC-USD)",
            value="INFY.NS"
        )
        ticker     = custom_ticker.strip().upper()
        stock_name = ticker

    st.markdown("---")

    period_label     = st.selectbox("Time Period", list(PERIOD_MAP.keys()), index=3)
    period, interval = PERIOD_MAP[period_label]

    st.markdown("**Technical Indicators**")
    show_ma     = st.checkbox("MA20 / MA50",    value=True)
    show_bb     = st.checkbox("Bollinger Bands", value=False)
    show_rsi    = st.checkbox("RSI",             value=True)
    show_macd   = st.checkbox("MACD",            value=False)
    show_volume = st.checkbox("Volume",          value=True)

    st.markdown("---")
    st.markdown("**Auto Refresh**")
    auto_refresh     = st.toggle("Enable", value=False)
    refresh_interval = st.slider("Every (seconds)", 30, 300, 60, step=30,
                                  disabled=not auto_refresh)

    st.markdown("---")
    st.markdown("**Portfolio Tracker**")
    all_labels       = list(ALL_STOCKS.keys())
    portfolio_stocks = st.multiselect(
        "Compare stocks",
        options=all_labels,
        default=all_labels[:3] if len(all_labels) >= 3 else all_labels
    )

# ================================================
# AUTO REFRESH
# ================================================
if auto_refresh:
    st.markdown(
        f"🔄 Auto-refreshing every **{refresh_interval}s** | "
        f"Last update: `{datetime.now().strftime('%H:%M:%S')}`"
    )
    time.sleep(refresh_interval)
    st.rerun()

# ================================================
# LIVE PRICE HEADER
# ================================================
price, change, pct = get_live_price(ticker)
info         = get_stock_info(ticker)
display_name = info.get("longName", stock_name)

col_title, col_p1, col_p2, col_p3, col_p4, col_p5 = st.columns([3, 1.5, 1.5, 1.5, 1.5, 1.5])

with col_title:
    st.markdown(f"## {display_name}")
    st.caption(
        f"📍 `{ticker}` &nbsp;|&nbsp; "
        f"🏭 {info.get('sector','—')} &nbsp;|&nbsp; "
        f"🏢 {info.get('industry','—')}"
    )

if price:
    arrow = "▲" if change >= 0 else "▼"
    with col_p1:
        st.metric("Live Price", f"₹{price:,.2f}", f"{arrow} {pct}%")
    with col_p2:
        mc = info.get("marketCap")
        st.metric("Mkt Cap", f"₹{mc/1e9:.1f}B" if mc else "—")
    with col_p3:
        st.metric("52W High", f"₹{info.get('fiftyTwoWeekHigh','—')}")
    with col_p4:
        st.metric("52W Low",  f"₹{info.get('fiftyTwoWeekLow','—')}")
    with col_p5:
        st.metric("P/E Ratio", f"{info.get('trailingPE','—')}")

st.markdown("---")

# ================================================
# OHLCV DATA
# ================================================
data = load_data(ticker, period, interval)

if data.empty:
    st.error(f"❌ No data found for **{ticker}**. Please check the ticker symbol.")
    st.stop()

close_s              = data['Close'].squeeze()
data['MA20']         = close_s.rolling(20).mean()
data['MA50']         = close_s.rolling(50).mean()
data['RSI']          = compute_rsi(close_s)
data['MACD'], data['Signal'], data['Hist'] = compute_macd(close_s)
data['BB_upper'], data['BB_mid'], data['BB_lower'] = compute_bollinger(close_s)

# ================================================
# TABS
# ================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Chart & Analysis",
    "🔥 Market Movers",
    "🌍 Sector View",
    "💼 Portfolio",
    "📰 News",
])

# ─────────────────────────────────────────────────
# TAB 1 — Chart
# ─────────────────────────────────────────────────
with tab1:
    rows           = 1
    row_heights    = [0.6]
    subplot_titles = ["Price"]

    if show_volume: rows += 1; row_heights.append(0.13); subplot_titles.append("Volume")
    if show_rsi:    rows += 1; row_heights.append(0.13); subplot_titles.append("RSI (14)")
    if show_macd:   rows += 1; row_heights.append(0.14); subplot_titles.append("MACD")

    fig = make_subplots(
        rows=rows, cols=1, shared_xaxes=True,
        row_heights=row_heights, vertical_spacing=0.04,
        subplot_titles=subplot_titles
    )

    fig.add_trace(go.Candlestick(
        x=data.index,
        open=data['Open'].squeeze(), high=data['High'].squeeze(),
        low=data['Low'].squeeze(),   close=data['Close'].squeeze(),
        name="Price",
        increasing_line_color="#00d4aa",
        decreasing_line_color="#ff4b6e"
    ), row=1, col=1)

    if show_ma:
        fig.add_trace(go.Scatter(x=data.index, y=data['MA20'], name="MA20",
                                  line=dict(color="#f7b731", width=1.5)), row=1, col=1)
        fig.add_trace(go.Scatter(x=data.index, y=data['MA50'], name="MA50",
                                  line=dict(color="#a55eea", width=1.5)), row=1, col=1)
    if show_bb:
        fig.add_trace(go.Scatter(x=data.index, y=data['BB_upper'], name="BB Upper",
                                  line=dict(color="rgba(100,200,255,0.6)", dash="dot", width=1)), row=1, col=1)
        fig.add_trace(go.Scatter(x=data.index, y=data['BB_lower'], name="BB Lower",
                                  fill='tonexty', fillcolor='rgba(100,200,255,0.05)',
                                  line=dict(color="rgba(100,200,255,0.6)", dash="dot", width=1)), row=1, col=1)

    cur = 2
    if show_volume:
        colors = ['#00d4aa' if c >= o else '#ff4b6e'
                  for c, o in zip(data['Close'].squeeze(), data['Open'].squeeze())]
        fig.add_trace(go.Bar(x=data.index, y=data['Volume'].squeeze(),
                              name="Volume", marker_color=colors, opacity=0.7), row=cur, col=1)
        cur += 1

    if show_rsi:
        fig.add_trace(go.Scatter(x=data.index, y=data['RSI'], name="RSI",
                                  line=dict(color="#fd9644", width=1.5)), row=cur, col=1)
        fig.add_hline(y=70, line_dash="dot", line_color="red",   opacity=0.5, row=cur, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color="green", opacity=0.5, row=cur, col=1)
        cur += 1

    if show_macd:
        fig.add_trace(go.Scatter(x=data.index, y=data['MACD'],   name="MACD",
                                  line=dict(color="#45aaf2", width=1.5)), row=cur, col=1)
        fig.add_trace(go.Scatter(x=data.index, y=data['Signal'], name="Signal",
                                  line=dict(color="#ff6b81", width=1.5)), row=cur, col=1)
        hist_c = ['#00d4aa' if v >= 0 else '#ff4b6e' for v in data['Hist'].fillna(0)]
        fig.add_trace(go.Bar(x=data.index, y=data['Hist'], name="Histogram",
                              marker_color=hist_c, opacity=0.6), row=cur, col=1)

    fig.update_layout(
        height=650, template="plotly_dark",
        paper_bgcolor="#0e0e1a", plot_bgcolor="#0e0e1a",
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
        margin=dict(l=0, r=0, t=40, b=0)
    )
    st.plotly_chart(fig, use_container_width=True)

    col_rec, col_pred, col_stats = st.columns(3)

    with col_rec:
        st.markdown("### 🤖 AI Recommendation")
        latest = data.dropna().iloc[-1]
        c     = float(latest['Close'])
        m20   = float(latest['MA20'])
        m50   = float(latest['MA50'])
        rsi_v = float(latest['RSI']) if not pd.isna(latest['RSI']) else 50.0
        rec, reason = ai_recommendation(c, m20, m50, rsi_v)
        st.markdown(f"## {rec}")
        st.caption(reason)
        st.progress(min(int(rsi_v), 100), text=f"RSI: {rsi_v:.1f}")

    with col_pred:
        st.markdown("### 📈 Price Prediction")
        pred_price = predict_next(data.dropna(subset=['Close']))
        diff       = pred_price - float(close_s.iloc[-1])
        st.metric("Tomorrow's Estimate", f"₹{pred_price:,.2f}",
                  delta=f"{'▲' if diff >= 0 else '▼'} ₹{abs(diff):.2f}")
        st.caption("⚠️ Linear regression only. Not financial advice.")

    with col_stats:
        st.markdown("### 📊 Quick Stats")
        returns = close_s.pct_change().dropna()
        vol     = returns.std() * np.sqrt(252) * 100
        total_r = ((close_s.iloc[-1] - close_s.iloc[0]) / close_s.iloc[0]) * 100
        st.metric("Period Return",         f"{total_r:.2f}%")
        st.metric("Annualised Volatility", f"{vol:.2f}%")
        st.metric("Avg Daily Volume",      f"{int(data['Volume'].squeeze().mean()):,}")

    csv = data.to_csv().encode('utf-8')
    st.download_button("📥 Download CSV", csv, f"{ticker}_data.csv", "text/csv")

# ─────────────────────────────────────────────────
# TAB 2 — Market Movers
# ─────────────────────────────────────────────────
with tab2:
    st.subheader("🔥 Market Movers")
    st.info(
        f"NSE has **{stock_count:,}** listed stocks. "
        "Scanning all of them live would be too slow, so use the options below to pick your scan universe."
    )

    scan_choice = st.radio(
        "Scan Universe",
        ["Top 150 Large/Mid-caps (Fast)", "Custom — pick any NSE stocks"],
        horizontal=True
    )

    # Built-in representative universe (~150 stocks)
    LARGE_MIDCAP_KEYWORDS = [
        "RELIANCE","TCS","HDFCBANK","INFY","ICICIBANK","ITC","LT","SBIN",
        "AXISBANK","WIPRO","ADANIENT","ADANIPORTS","ASIANPAINT","BAJFINANCE",
        "BHARTIARTL","HCLTECH","HINDUNILVR","KOTAKBANK","MARUTI","NESTLEIND",
        "NTPC","ONGC","POWERGRID","SUNPHARMA","TATAMOTORS","TATASTEEL","TECHM",
        "TITAN","ULTRACEMCO","UPL","ZOMATO","PAYTM","NYKAA","HAL","BEL",
        "IRFC","PFC","RECLTD","LICI","COALINDIA","VEDL","HINDALCO","JSWSTEEL",
        "CIPLA","LUPIN","DRREDDY","DIVISLAB","APOLLOHOSP","DLF","PERSISTENT",
        "LTIM","COFORGE","TATAELXSI","KPITTECH","POLYCAB","DIXON","PIDILITIND",
        "HAVELLS","GODREJCP","MARICO","DABUR","COLPAL","PAGEIND","SRF","PIIND",
        "MUTHOOTFIN","CROMPTON","FORTIS","MAXHEALTH","SHREECEM","GRASIM","ACC",
        "AMBUJACEM","MPHASIS","SIEMENS","ABB","CUMMINSIND","NMDC","INDIGO",
        "HDFCLIFE","SBILIFE","ANGELONE","BSE","MANKIND","TATACONSUM","TATAPOWER",
        "OBEROIRLTY","GODREJPROP","PRESTIGE","BIOCON","TORNTPHARM","ALKEM",
        "EMAMILTD","BAJAJELEC","KAYNES","HAPPSTMNDS","ZENSARTECH","IRCON",
        "BHARATFORG","VOLTAS","NUVOCO","BAJAJFINSV","MOTHERSON","SCHAEFFLER",
        "TIINDIA","SOLARINDS","RAILVIKAS","RVNL","IREDA","NHPC","SJVN","CESC",
        "TORNTPOWER","ADANIGREEN","ADANIPOWER","TATACOMM","ROUTE","DMART",
        "NAUKRI","JUSTDIAL","CARTRADE","EASEMYTRIP","YESBANK","IDFCFIRSTB",
        "BANDHANBNK","AUBANK","FEDERALBNK","INDUSINDBK","PNB","BANKBARODA",
        "CANBK","UCOBANK","INDIANB","UNIONBANK","MAHABANK","CENTRALBK",
    ]

    FAST_UNIVERSE = {
        k: v for k, v in ALL_STOCKS.items()
        if any(kw in v.replace(".NS","").replace(".BO","") for kw in LARGE_MIDCAP_KEYWORDS)
    }

    if scan_choice == "Custom — pick any NSE stocks":
        custom_scan = st.multiselect(
            f"Pick stocks to scan (out of {stock_count:,})",
            list(ALL_STOCKS.keys()),
            default=list(FAST_UNIVERSE.keys())[:20]
        )
        SCAN_STOCKS = {k: ALL_STOCKS[k] for k in custom_scan}
    else:
        SCAN_STOCKS = FAST_UNIVERSE
        st.caption(f"Scanning {len(SCAN_STOCKS)} stocks…")

    @st.cache_data(ttl=120)
    def get_movers(stocks_tuple):
        results = []
        for label, tick in stocks_tuple:
            try:
                df = yf.download(tick, period="5d", progress=False, threads=False)
                if df.empty or len(df) < 2:
                    continue
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                cl  = df['Close'].squeeze()
                chg = ((cl.iloc[-1] - cl.iloc[-2]) / cl.iloc[-2]) * 100
                sym = tick.replace(".NS","").replace(".BO","")
                company = label.split("[")[0].strip() if "[" in label else label
                results.append({
                    "Company":   company,
                    "Symbol":    sym,
                    "Price (₹)": round(float(cl.iloc[-1]), 2),
                    "Change %":  round(float(chg), 2),
                })
            except:
                continue
        return pd.DataFrame(results).sort_values("Change %", ascending=False)

    with st.spinner(f"Scanning {len(SCAN_STOCKS)} stocks…"):
        movers = get_movers(tuple(SCAN_STOCKS.items()))

    if not movers.empty:
        col_g, col_l = st.columns(2)
        with col_g:
            st.markdown("### 🟢 Top 10 Gainers")
            g = movers.head(10).copy()
            g["Change %"] = g["Change %"].apply(lambda x: f"+{x:.2f}%")
            st.dataframe(g[["Company","Symbol","Price (₹)","Change %"]],
                         use_container_width=True, hide_index=True)
        with col_l:
            st.markdown("### 🔴 Top 10 Losers")
            l = movers.tail(10).iloc[::-1].copy()
            l["Change %"] = l["Change %"].apply(lambda x: f"{x:.2f}%")
            st.dataframe(l[["Company","Symbol","Price (₹)","Change %"]],
                         use_container_width=True, hide_index=True)

        st.markdown("### 📊 All Scanned Stocks")
        st.dataframe(movers, use_container_width=True, hide_index=True)

        fig_bar = go.Figure(go.Bar(
            x=movers["Symbol"], y=movers["Change %"],
            marker_color=["#00d4aa" if v >= 0 else "#ff4b6e" for v in movers["Change %"]],
            text=movers["Change %"].apply(lambda x: f"{x:+.2f}%"),
            textposition="outside"
        ))
        fig_bar.update_layout(template="plotly_dark", paper_bgcolor="#0e0e1a",
                               plot_bgcolor="#0e0e1a", height=380,
                               margin=dict(l=0, r=0, t=20, b=0), xaxis_tickangle=-45)
        st.plotly_chart(fig_bar, use_container_width=True)

# ─────────────────────────────────────────────────
# TAB 3 — Sector View
# ─────────────────────────────────────────────────
with tab3:
    st.subheader("🌍 Sector-wise Performance")

    @st.cache_data(ttl=3600)
    def build_sector_perf(stocks_tuple):
        sector_data = {}
        for label, tick in stocks_tuple[:100]:
            try:
                df = yf.download(tick, period="5d", progress=False, threads=False)
                if df.empty or len(df) < 2:
                    continue
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                cl  = df['Close'].squeeze()
                chg = ((cl.iloc[-1] - cl.iloc[-2]) / cl.iloc[-2]) * 100
                sec = yf.Ticker(tick).info.get("sector", "Other") or "Other"
                sector_data.setdefault(sec, []).append(float(chg))
            except:
                continue
        return {k: round(np.mean(v), 2) for k, v in sector_data.items()}

    with st.spinner("Building sector map…"):
        sector_avg = build_sector_perf(tuple(list(FAST_UNIVERSE.items())[:100]))

    if sector_avg:
        sec_df = (pd.DataFrame(list(sector_avg.items()), columns=["Sector","Avg Change %"])
                    .sort_values("Avg Change %"))

        fig_sec = go.Figure(go.Bar(
            x=sec_df["Avg Change %"], y=sec_df["Sector"], orientation="h",
            marker_color=["#00d4aa" if v >= 0 else "#ff4b6e" for v in sec_df["Avg Change %"]],
            text=sec_df["Avg Change %"].apply(lambda x: f"{x:+.2f}%"),
            textposition="outside"
        ))
        fig_sec.update_layout(template="plotly_dark", paper_bgcolor="#0e0e1a",
                               plot_bgcolor="#0e0e1a", height=450,
                               margin=dict(l=0, r=0, t=20, b=0))
        st.plotly_chart(fig_sec, use_container_width=True)

        c1, c2, c3 = st.columns(3)
        with c1: st.metric("🏆 Best Sector",  sec_df.iloc[-1]["Sector"], f"{sec_df.iloc[-1]['Avg Change %']:+.2f}%")
        with c2: st.metric("📉 Worst Sector", sec_df.iloc[0]["Sector"],  f"{sec_df.iloc[0]['Avg Change %']:+.2f}%")
        with c3:
            pos = (sec_df["Avg Change %"] >= 0).sum()
            st.metric("Sectors Up / Down", f"{pos} / {len(sec_df) - pos}")

# ─────────────────────────────────────────────────
# TAB 4 — Portfolio
# ─────────────────────────────────────────────────
with tab4:
    st.subheader("💼 Portfolio Comparison")
    if not portfolio_stocks:
        st.info("Select stocks from the sidebar to compare.")
    else:
        @st.cache_data(ttl=120)
        def get_portfolio_data(labels_tuple, period, interval):
            dfs = {}
            for label in labels_tuple:
                tick = ALL_STOCKS.get(label)
                if not tick:
                    continue
                df = yf.download(tick, period=period, interval=interval,
                                  progress=False, threads=False)
                if not df.empty:
                    if isinstance(df.columns, pd.MultiIndex):
                        df.columns = df.columns.get_level_values(0)
                    sym = tick.replace(".NS","").replace(".BO","")
                    dfs[sym] = df['Close'].squeeze()
            return dfs

        with st.spinner("Loading portfolio data…"):
            port = get_portfolio_data(tuple(portfolio_stocks), period, interval)

        palette = ["#00d4aa","#f7b731","#a55eea","#45aaf2","#fd9644",
                   "#ff6b81","#26de81","#4bcffa","#fed330","#fc5c65"]
        fig_p = go.Figure()
        for i, (sym, series) in enumerate(port.items()):
            norm = (series / series.iloc[0]) * 100
            fig_p.add_trace(go.Scatter(
                x=series.index, y=norm, name=sym,
                line=dict(color=palette[i % len(palette)], width=2)
            ))
        fig_p.update_layout(
            title="Normalised Return (Base = 100)",
            template="plotly_dark", paper_bgcolor="#0e0e1a", plot_bgcolor="#0e0e1a",
            height=450, margin=dict(l=0, r=0, t=50, b=0),
            legend=dict(orientation="h", y=-0.15)
        )
        st.plotly_chart(fig_p, use_container_width=True)

        summary = []
        for sym, series in port.items():
            ret = ((series.iloc[-1] - series.iloc[0]) / series.iloc[0]) * 100
            vol = series.pct_change().std() * np.sqrt(252) * 100
            summary.append({
                "Symbol":            sym,
                "Current (₹)":       f"₹{series.iloc[-1]:.2f}",
                "Period Return":     f"{ret:+.2f}%",
                "Volatility (Ann.)": f"{vol:.2f}%",
            })
        st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)

# ─────────────────────────────────────────────────
# TAB 5 — News
# ─────────────────────────────────────────────────
with tab5:
    st.subheader(f"📰 Latest News — {display_name}")
    with st.spinner("Fetching news…"):
        news = get_news(ticker)

    if not news:
        st.info("No recent news found for this stock.")
    else:
        for article in news:
            title     = article.get("title", "No title")
            link      = article.get("link", "#")
            publisher = article.get("publisher", "Unknown")
            pub_time  = article.get("providerPublishTime")
            pub_str   = datetime.fromtimestamp(pub_time).strftime("%d %b %Y, %H:%M") if pub_time else ""
            col_n, col_l = st.columns([5, 1])
            with col_n:
                st.markdown(f"**{title}**")
                st.caption(f"🗞️ {publisher} &nbsp;|&nbsp; 🕐 {pub_str}")
            with col_l:
                st.markdown(f"[Read →]({link})", unsafe_allow_html=True)
            st.markdown("---")

# ─────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────
st.markdown("""
<div style='text-align:center;color:#555;font-size:12px;margin-top:40px;'>
⚠️ For educational purposes only. Not financial advice. Data: Yahoo Finance &amp; NSE India.
</div>
""", unsafe_allow_html=True)
