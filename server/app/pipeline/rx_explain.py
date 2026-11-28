"""
Build a simple Hindi sentence for each RxItem using data/rx/hindi_templates.json,
plus the morning / afternoon / night dose slots the patient screen and PDF show.

Output example:
  "Paracetamol 500 mg की एक गोली, दिन में तीन बार, खाना खाने के बाद, 3 दिन तक।"
"""
from __future__ import annotations

import json
from functools import lru_cache

from ..paths import DATA_DIR
from .rx_parse import RxItem

# Which times of day each frequency code covers: morning, afternoon, night.
_SLOTS: dict[str, tuple[bool, bool, bool]] = {
    "od": (True, False, False),
    "morning": (True, False, False),
    "bd": (True, False, True),
    "morning_evening": (True, False, True),
    "tds": (True, True, True),
    "qid": (True, True, True),
    "at_night": (False, False, True),
}


@lru_cache(maxsize=1)
def _templates() -> dict:
    with open(DATA_DIR / "rx" / "hindi_templates.json", encoding="utf-8") as fh:
        return json.load(fh)


def dose_slots(frequency: str) -> dict[str, bool]:
    m, a, n = _SLOTS.get(frequency or "", (False, False, False))
    return {"morning": m, "afternoon": a, "night": n}


def duration_text(item: RxItem, lang: str = "en") -> str:
    if item.duration_days:
        n = item.duration_days
        return f"{n} दिन" if lang == "hi" else f"{n} day{'s' if n != 1 else ''}"
    if item.duration_weeks:
        n = item.duration_weeks
        return f"{n} हफ़्ते" if lang == "hi" else f"{n} week{'s' if n != 1 else ''}"
    return ""


def explain_item(item: RxItem) -> str:
    """Return one Hindi sentence for a single RxItem."""
    if item.parse_error:
        return f"[{item.original_line}]"

    t = _templates()

    form_hi = t["form"].get(item.form, item.form)
    count_hi = t["count"].get(item.dose_count, item.dose_count)

    name_part = item.medicine
    if item.strength:
        name_part = f"{name_part} {item.strength}"

    parts: list[str] = [f"{name_part} की {count_hi} {form_hi}"]

    if item.frequency:
        freq_hi = t["frequency"].get(item.frequency, "")
        if freq_hi:
            parts.append(freq_hi)

    if item.timing:
        timing_hi = t["timing"].get(item.timing, "")
        if timing_hi:
            parts.append(timing_hi)

    if item.duration_days:
        tpl = t.get("duration_days", "{n} दिन तक")
        parts.append(tpl.replace("{n}", str(item.duration_days)))
    elif item.duration_weeks:
        tpl = t.get("duration_weeks", "{n} हफ़्ते तक")
        parts.append(tpl.replace("{n}", str(item.duration_weeks)))

    return ", ".join(parts) + "।"


def explain_items(items: list[RxItem]) -> str:
    """Full Hindi explanation as numbered sentences."""
    return " ".join(explain_item(i) for i in items if i is not None)


def timing_hi(code: str) -> str:
    return _templates()["timing"].get(code, "") if code else ""


def follow_up_hi(days: int | None) -> str:
    if not days:
        return ""
    return f"{days} दिन बाद फिर से दिखाइए।"
