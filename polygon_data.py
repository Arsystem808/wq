
import os
import time
import requests
import pandas as pd
from datetime import datetime, timedelta

API_KEY = os.getenv("POLYGON_API_KEY")

def _dt(d):
    return d.strftime("%Y-%m-%d")

def get_price_data(ticker: str, lookback_years: int = 5, timespan: str = "day") -> pd.DataFrame:
    """Загружаем дневные свечи у Polygon за lookback_years назад до сегодня."""
    if not API_KEY:
        raise RuntimeError("POLYGON_API_KEY не установлен.")
    end = datetime.utcnow().date()
    start = end - timedelta(days=365*lookback_years + 10)
    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/{timespan}/{_dt(start)}/{_dt(end)}?adjusted=true&sort=asc&limit=50000&apiKey={API_KEY}"
    r = requests.get(url, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"Polygon HTTP {r.status_code}: {r.text[:160]}")
    payload = r.json()
    if payload.get("status") not in ("OK", "DELAYED"):
        raise RuntimeError(f"Polygon status: {payload.get('status')}")
    rows = payload.get("results", [])
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["t"] = pd.to_datetime(df["t"], unit="ms")
    df = df.rename(columns={"o":"Open","h":"High","l":"Low","c":"Close","v":"Volume"})
    df = df.set_index("t").sort_index()
    # чистим нулевые бары
    df = df[df["High"]>0]
    return df
