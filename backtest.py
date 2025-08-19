
import pandas as pd
from typing import Tuple
from polygon_data import get_price_data
from core_strategy import analyze_market

def run_backtest(ticker: str, horizon: str) -> Tuple[pd.DataFrame, dict]:
    df = get_price_data(ticker, lookback_years=5)
    if df is None or df.empty:
        return pd.DataFrame(), {"error": "нет данных"}

    trades = []
    pos = None  # {"side":"long"/"short","entry":price,"sl":float,"tp":float}
    balance = 1.0

    for i in range(100, len(df)):  # пропускаем прогрев
        sub = df.iloc[:i]
        price = sub["Close"].iloc[-1]
        signal, plan = analyze_market(sub, horizon)

        if pos is None:
            if signal == "BUY" and plan.get("entry"):
                lo, hi = plan["entry"]
                entry = (lo+hi)/2
                pos = {"side":"long","entry":entry,"sl": plan.get("sl", entry*0.95),
                       "tp": plan.get("tp1", (entry*1.02,entry*1.03))[1]}
                trades.append([sub.index[-1], "OPEN_LONG", entry])
            elif signal == "SHORT" and plan.get("entry"):
                lo, hi = plan["entry"]
                entry = (lo+hi)/2
                pos = {"side":"short","entry":entry,"sl": plan.get("sl", entry*1.05),
                       "tp": plan.get("tp1", (entry*0.98,entry*0.97))[0]}
                trades.append([sub.index[-1], "OPEN_SHORT", entry])
        else:
            # проверка выхода по SL/TP
            if pos["side"] == "long":
                if price <= pos["sl"]:
                    pnl = (pos["sl"]-pos["entry"])/pos["entry"]
                    balance *= (1+pnl)
                    trades.append([sub.index[-1], "SL_LONG", pos["sl"]]); pos = None
                elif price >= pos["tp"]:
                    pnl = (pos["tp"]-pos["entry"])/pos["entry"]
                    balance *= (1+pnl)
                    trades.append([sub.index[-1], "TP_LONG", pos["tp"]]); pos = None
            else:
                if price >= pos["sl"]:
                    pnl = (pos["entry"]-pos["sl"])/pos["entry"]
                    balance *= (1+pnl)
                    trades.append([sub.index[-1], "SL_SHORT", pos["sl"]]); pos = None
                elif price <= pos["tp"]:
                    pnl = (pos["entry"]-pos["tp"])/pos["entry"]
                    balance *= (1+pnl)
                    trades.append([sub.index[-1], "TP_SHORT", pos["tp"]]); pos = None

    df_trades = pd.DataFrame(trades, columns=["Дата","Событие","Цена"])
    stats = {"trades": len(df_trades), "balance_mult": round(balance, 4)}
    return df_trades, stats
