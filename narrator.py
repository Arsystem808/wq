
from core_strategy import suggest_levels_for_ui

def make_narration(ticker: str, horizon: str, signal: str, plan: dict) -> str:
    # Никаких упоминаний индикаторов/пивотов. Только цены/действия.
    h = horizon.replace("(1–5 дней)", "").replace("(1–4 недели)", "").replace("(1–6 месяцев)", "").strip()
    header = f"**{ticker} — {h}**\n"
    if signal == "BUY":
        lead = "Беру сторону спроса: вижу потенциал для набора из нижних ценовых зон."
    elif signal == "SHORT":
        lead = "Переход в защиту: перегретость сверху, работаем от слабости."
    else:
        lead = "Сейчас лучше переждать — преимущество не на нашей стороне."
    core = suggest_levels_for_ui(plan)
    txt = header + lead + ("\n— " + core if core else "")
    # Альтернативный сценарий для опытных
    alt = plan.get("alt")
    if alt:
        if alt["scenario"] == "aggr_short":
            txt += f"\nАльтернатива для опытных: точка на текущих с быстрой фиксацией к верхней ступени и перезапуском к срединной зоне. Защита строго выше экстремума ({alt['sl']:.2f})."
        else:
            txt += f"\nАльтернатива для опытных: проба из текущих с фиксацией по ходу к средним ценам. Защита под ближайшими минимумами ({alt['sl']:.2f})."
    txt += "\nРаботаем без суеты: если сценарий ломается — быстро выходим и ждём новую формацию."
    return txt
