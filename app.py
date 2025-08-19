
import os
import streamlit as st
import pandas as pd

from polygon_data import get_price_data
from core_strategy import analyze_market, suggest_levels_for_ui
from narrator import make_narration
from backtest import run_backtest

st.set_page_config(page_title="CapIntel‑Q (Polygon)", layout="wide")
st.title("🧭 CapIntel‑Q — Polygon Edition")

st.sidebar.header("Диагностика")
st.sidebar.write(f"Python: {os.sys.version.split()[0]}")
st.sidebar.write("Polygon ключ: " + ("OK" if os.getenv("POLYGON_API_KEY") else "—"))

ticker = st.text_input("Введите тикер (например, QQQ, AAPL, X:BTCUSD):", "QQQ")
horizon = st.selectbox("Горизонт:", ["Краткосрок (1–5 дней)", "Среднесрок (1–4 недели)", "Долгосрок (1–6 месяцев)"])

col1, col2 = st.columns(2)
with col1:
    if st.button("Проанализировать"):
        with st.spinner("Загружаем данные и формируем взгляд..."):
            try:
                df = get_price_data(ticker, lookback_years=5)
                if df is None or df.empty:
                    st.error("Нет данных по тикеру.")
                else:
                    signal, plan = analyze_market(df, horizon)
                    text = make_narration(ticker, horizon, signal, plan)
                    st.markdown("### 🧠 Результат")
                    st.write(text)
            except Exception as e:
                st.error(f"Ошибка анализа: {e}")

with col2:
    if st.button("Запустить бэктест"):
        with st.spinner("Считаем бэктест..."):
            try:
                trades, stats = run_backtest(ticker, horizon)
                st.markdown("### 📊 Результаты бэктеста")
                if isinstance(trades, pd.DataFrame) and not trades.empty:
                    st.dataframe(trades)
                st.write(stats)
            except Exception as e:
                st.error(f"Ошибка бэктеста: {e}")

st.caption("CapIntel‑Q говорит «человеческим» языком и не раскрывает внутренние расчёты.")
