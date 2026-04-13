import streamlit as st
from binance.client import Client
import pandas as pd
from ta.momentum import RSIIndicator
from datetime import datetime
import plotly.graph_objects as go
import time

# ===== CONFIG =====
st.set_page_config(page_title="Black Oveja Trading", layout="wide")
client = Client()

# ===== SIDEBAR =====
st.sidebar.title("⚙️ Control")

symbol = st.sidebar.selectbox(
    "Criptomoneda",
    ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
)

# ===== ESTADO =====
if "running" not in st.session_state:
    st.session_state.running = False

if "balance" not in st.session_state:
    st.session_state.balance = 1000
    st.session_state.btc = 0
    st.session_state.in_position = False
    st.session_state.buy_price = 0
    st.session_state.trades = []

# ===== BOTONES =====
col_btn1, col_btn2 = st.columns(2)

if col_btn1.button("▶️ Iniciar Bot"):
    st.session_state.running = True

if col_btn2.button("⏹ Detener Bot"):
    st.session_state.running = False

# ===== DATA =====
def get_data():
    klines = client.get_klines(symbol=symbol, interval="1m", limit=100)
    
    df = pd.DataFrame(klines, columns=[
        "time","open","high","low","close","volume",
        "close_time","qav","trades","tbbav","tbqav","ignore"
    ])

    df["close"] = df["close"].astype(float)
    df["open"] = df["open"].astype(float)
    df["high"] = df["high"].astype(float)
    df["low"] = df["low"].astype(float)

    return df

# ===== HEADER =====
st.title("🐺 Black Oveja Trading AI")

# ===== EJECUCIÓN CONTROLADA =====
if st.session_state.running:

    df = get_data()
    price = df["close"].iloc[-1]
    rsi = RSIIndicator(close=df["close"], window=14).rsi().iloc[-1]

    # ===== BOT =====
    if rsi < 40 and not st.session_state.in_position:
        st.session_state.btc = st.session_state.balance / price
        st.session_state.balance = 0
        st.session_state.in_position = True
        st.session_state.buy_price = price

        st.session_state.trades.append({
            "tipo": "COMPRA",
            "precio": price,
            "fecha": datetime.now()
        })

    elif st.session_state.in_position and rsi > 60:
        st.session_state.balance = st.session_state.btc * price
        st.session_state.btc = 0
        st.session_state.in_position = False

        st.session_state.trades.append({
            "tipo": "VENTA",
            "precio": price,
            "fecha": datetime.now()
        })

    # Espera + refresh automático
    time.sleep(3)
    st.rerun()

else:
    df = get_data()
    price = df["close"].iloc[-1]
    rsi = RSIIndicator(close=df["close"], window=14).rsi().iloc[-1]

# ===== MÉTRICAS =====
profit = st.session_state.balance - 1000

col1, col2, col3, col4 = st.columns(4)

col1.metric("💰 Precio", f"${round(price,2)}")
col2.metric("📊 RSI", round(rsi,2))
col3.metric("💵 Balance", round(st.session_state.balance,2))
col4.metric("📈 PnL", round(profit,2))

# ===== GRÁFICO =====
df["ema20"] = df["close"].ewm(span=20).mean()

fig = go.Figure()

fig.add_trace(go.Candlestick(
    x=df.index,
    open=df["open"],
    high=df["high"],
    low=df["low"],
    close=df["close"]
))

fig.add_trace(go.Scatter(
    x=df.index,
    y=df["ema20"],
    name="EMA 20"
))

fig.update_layout(
    template="plotly_dark",
    title="📊 Mercado en Vivo",
    xaxis_rangeslider_visible=False
)

st.plotly_chart(fig, use_container_width=True)

# ===== HISTORIAL =====
st.subheader("📜 Historial")

if st.session_state.trades:
    st.dataframe(pd.DataFrame(st.session_state.trades))
else:
    st.write("Sin operaciones aún")