
import numpy as np
import pandas as pd
from typing import Dict, Tuple

# ===== ВСПОМОГАТЕЛЬНЫЕ =====

def _prev_period_ohlc(df: pd.DataFrame, rule: str) -> Dict[str,float]:
    # Берём ПРЕДЫДУЩИЙ полностью завершённый период
    agg = df.resample(rule).agg({"Open":"first","High":"max","Low":"min","Close":"last"})
    if len(agg) < 2:
        ref = agg.iloc[-1]
    else:
        ref = agg.iloc[-2]
    return {"H": float(ref["High"]), "L": float(ref["Low"]), "C": float(ref["Close"])}

def _fib_pivots(H, L, C) -> Dict[str,float]:
    P = (H + L + C) / 3.0
    rng = H - L
    return {
        "P": P,
        "R1": P + 0.382*rng, "S1": P - 0.382*rng,
        "R2": P + 0.618*rng, "S2": P - 0.618*rng,
        "R3": P + 1.000*rng, "S3": P - 1.000*rng,
    }

def _run_length(series: pd.Series) -> Tuple[int,int]:
    dif = series.diff()
    up = 0; dn = 0
    for d in reversed(dif.tail(100)):  # смотрим недавние 100 баров
        if d>0:
            up += 1
            if dn>0: break
        elif d<0:
            dn += 1
            if up>0: break
        else:
            break
    return up, dn

def _near(price: float, level: float, tol: float) -> bool:
    return abs(price - level) <= tol

def _span_to_text(a: float, b: float) -> str:
    lo, hi = (a,b) if a<=b else (b,a)
    return f"${lo:,.2f}–${hi:,.2f}"

# ===== ОСНОВНАЯ ЛОГИКА =====

def _choose_pivots(df: pd.DataFrame, horizon: str) -> Dict[str,float]:
    if horizon.startswith("Краткосрок"):
        base = _prev_period_ohlc(df, "W-FRI")   # предыдущая неделя
    elif horizon.startswith("Среднесрок"):
        base = _prev_period_ohlc(df, "M")       # предыдущий месяц
    else:
        base = _prev_period_ohlc(df, "Y")       # предыдущий год
    return _fib_pivots(base["H"], base["L"], base["C"])

def _tolerance(df: pd.DataFrame, horizon: str) -> float:
    atr_like = (df["High"] - df["Low"]).tail(20).mean()
    if np.isnan(atr_like) or atr_like==0:
        atr_like = (df["Close"].pct_change().tail(30).std() * df["Close"].iloc[-1])
    mult = 0.35 if horizon.startswith("Краткосрок") else (0.55 if horizon.startswith("Среднесрок") else 0.9)
    return max(atr_like*mult, df["Close"].iloc[-1]*0.002)  # минимум 0.2%

def analyze_market(df: pd.DataFrame, horizon: str):
    levels = _choose_pivots(df, horizon)
    close = float(df["Close"].iloc[-1])
    tol = _tolerance(df, horizon)
    up_run, dn_run = _run_length(df["Close"])

    # Правила «интуиции» в терминах зон (без раскрытия метрик)
    long_setup = (close < levels["S2"] + tol) and (dn_run >= (4 if horizon.startswith("Краткосрок") else 7))
    short_setup = (close > levels["R2"] - tol) and (up_run >= (4 if horizon.startswith("Краткосрок") else 7))

    plan = {"entry": None, "tp1": None, "tp2": None, "sl": None, "alt": None}

    if short_setup:
        # Базовый: работаем от верхней зоны
        entry_lo = levels["R1"] - tol*0.5
        entry_hi = levels["R1"] + tol*0.5
        plan["entry"] = (entry_lo, entry_hi)
        plan["tp1"] = (levels["P"] - tol*0.5, levels["P"] + tol*0.5)
        plan["tp2"] = (levels["S1"] - tol, levels["S1"] + tol)
        plan["sl"]  = levels["R2"] + tol
        # Альтернатива (для опытных): если был заход на экстремумы, первая цель — к предыдущей «ступени»
        plan["alt"] = {
            "scenario": "aggr_short",
            "entry_now": close,
            "tp1": (levels["R2"] - tol, levels["R2"] - 0.2*tol),
            "tp2": (levels["P"] - tol, levels["P"] + tol),
            "sl": levels["R3"] + tol,
        }
        return "SHORT", plan

    if long_setup:
        # Базовый: набираем из нижней зоны
        entry_lo = levels["S1"] - tol*0.5
        entry_hi = levels["S1"] + tol*0.5
        plan["entry"] = (entry_lo, entry_hi)
        plan["tp1"] = (levels["P"] - tol*0.5, levels["P"] + tol*0.5)
        plan["tp2"] = (levels["R1"] - tol, levels["R1"] + tol)
        plan["sl"]  = levels["S2"] - tol
        plan["alt"] = {
            "scenario": "aggr_long",
            "entry_now": close,
            "tp1": (levels["S1"] + 0.2*tol, levels["S1"] + tol),
            "tp2": (levels["R1"] - tol, levels["R1"] + tol),
            "sl": levels["S3"] - tol,
        }
        return "BUY", plan

    # Если явного преимущества нет — WAIT, но с планом «где брать»
    if close >= levels["P"]:
        # Ждём перегрева кверху, либо откат к опоре
        plan["entry"] = (levels["S1"] - tol, levels["S1"] + tol)
    else:
        plan["entry"] = (levels["R1"] - tol, levels["R1"] + tol)

    return "WAIT", plan

def suggest_levels_for_ui(plan: dict) -> str:
    """Форматируем диапазоны в человеко‑читаемый текст без терминов индикаторов."""
    def fmt(span):
        return _span_to_text(span[0], span[1]) if isinstance(span, tuple) else "—"
    txt = []
    if plan.get("entry"):
        txt.append(f"зона входа {fmt(plan['entry'])}")
    if plan.get("tp1"):
        txt.append(f"цель 1 {fmt(plan['tp1'])}")
    if plan.get("tp2"):
        txt.append(f"цель 2 {fmt(plan['tp2'])}")
    if plan.get("sl"):
        txt.append(f"защита около {plan['sl']:.2f}")
    return "; ".join(txt)
