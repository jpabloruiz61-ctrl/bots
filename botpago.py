import requests
import pandas as pd
import numpy as np
import time
import traceback
from binance.client import Client
import ta

# =========================
# CONFIG
# =========================
TELEGRAM_TOKEN = "8640254809:AAG_9Kb0KFxcLTcYkLSs8qSpmaJAuXiDBcs"
CHAT_ID = "146105797"

client = Client("", "")

SYMBOLS = [
    "BTCUSDT",
    "ETHUSDT",
    "BNBUSDT",
    "SOLUSDT",
    "XRPUSDT",
    "ADAUSDT"
]

INTERVAL = Client.KLINE_INTERVAL_15MINUTE

# =========================
# TELEGRAM
# =========================
def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": CHAT_ID, "text": msg})
    print("Telegram:", r.text)

# =========================
# DATA
# =========================
def get_data(symbol):
    klines = client.get_klines(symbol=symbol, interval=INTERVAL, limit=300)
    df = pd.DataFrame(klines, columns=[
        "time","open","high","low","close","volume",
        "ct","q","n","tbb","tbq","ig"
    ])
    df["close"] = df["close"].astype(float)
    df["high"] = df["high"].astype(float)
    df["low"] = df["low"].astype(float)
    df["volume"] = df["volume"].astype(float)
    return df.dropna()

# =========================
# ANALISIS PRO
# =========================
def analyze(df):
    df["ema200"] = ta.trend.ema_indicator(df["close"], window=200)
    df["rsi"] = ta.momentum.rsi(df["close"], window=14)

    last = df.iloc[-1]

    # FILTRO LATERAL
    ema_slope = df["ema200"].iloc[-1] - df["ema200"].iloc[-10]
    if abs(ema_slope) < 0.05:
        return None, None, None, None, None

    trend = "bullish" if last["close"] > last["ema200"] else "bearish"

    support = df["low"].rolling(20).min().iloc[-1]
    resistance = df["high"].rolling(20).max().iloc[-1]

    volume_mean = df["volume"].rolling(20).mean().iloc[-1]
    vol = last["volume"] > volume_mean

    # =====================
    # LONG
    # =====================
    if trend == "bullish" and last["close"] <= support * 1.01 and last["rsi"] < 45 and vol:
        sl = support
        tp = last["close"] + (last["close"] - sl) * 2
        return "LONG", last["close"], sl, tp, last["rsi"]

    # =====================
    # SHORT
    # =====================
    if trend == "bearish" and last["close"] >= resistance * 0.99 and last["rsi"] > 55 and vol:
        sl = resistance
        tp = last["close"] - (sl - last["close"]) * 2
        return "SHORT", last["close"], sl, tp, last["rsi"]

    return None, None, None, None, None

# =========================
# MENSAJE
# =========================
def build_msg(symbol, signal, price, sl, tp, rsi):
    return f"""
🚨 SEÑAL {signal} 🚨
Par: {symbol}

Entrada: {price:.4f}
SL: {sl:.4f}
TP: {tp:.4f}

RSI: {rsi:.2f}
"""

# =========================
# INICIO
# =========================
print("🚀 BOT CRYPTO PRO ACTIVO")
send_telegram("✅ BOT CRYPTO PRO ACTIVO - ANALIZANDO MERCADO")

# =========================
# LOOP PRINCIPAL
# =========================
while True:
    try:
        for symbol in SYMBOLS:
            print("Analizando:", symbol)

            df = get_data(symbol)
            signal, price, sl, tp, rsi = analyze(df)

            if signal:
                msg = build_msg(symbol, signal, price, sl, tp, rsi)
                send_telegram(msg)
                print("✅ Señal enviada:", symbol, signal)

        time.sleep(60)

    except Exception as e:
        print("❌ ERROR:")
        traceback.print_exc()
        input("ENTER para continuar...")