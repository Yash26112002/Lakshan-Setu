"""
Build a simple sentence for each RxItem in the patient's language (Hindi, Punjabi or Marathi) using
data/rx/rx_templates.json, plus the morning / afternoon / night dose slots the patient screen
and PDF show. Haryanvi patients get Hindi.

The doctor sets how often by picking the times of day, written as a dose pattern:
morning-afternoon-night, "1" for a dose and "0" for none ("1-0-1" = morning and night).

Output example (hi):
  "Paracetamol 500 mg की एक गोली, दिन में तीन बार, सुबह, दोपहर और रात, खाना खाने के बाद, 3 दिन तक।"
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

from ..paths import DATA_DIR
from .rx_item import RxItem

_PATTERN = re.compile(r"^([01])-([01])-([01])$")
_SLOT_KEYS = ("morning", "afternoon", "night")

# Fixed frequency codes saved by older builds, before the doctor could pick any pattern.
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
def _all_templates() -> dict:
    with open(DATA_DIR / "rx" / "rx_templates.json", encoding="utf-8") as fh:
        return json.load(fh)


def _t(lang: str) -> dict:
    """Template section for a patient language. hr (and anything unknown) reads Hindi."""
    return _all_templates()[lang if lang in ("pa", "mr") else "hi"]


def _slots_of(frequency: str) -> tuple[bool, bool, bool]:
    m = _PATTERN.match(frequency or "")
    if m:
        morning, afternoon, night = (d == "1" for d in m.groups())
        return morning, afternoon, night
    return _SLOTS.get(frequency or "", (False, False, False))


def dose_slots(frequency: str) -> dict[str, bool]:
    m, a, n = _slots_of(frequency)
    return {"morning": m, "afternoon": a, "night": n}


def frequency_text(frequency: str, lang: str = "hi") -> str:
    """How often, in the patient's language: "दिन में दो बार, सुबह और रात" for "1-0-1"."""
    t = _t(lang)
    if not _PATTERN.match(frequency or ""):
        return t["frequency"].get(frequency or "", "")
    on = [key for key, taken in zip(_SLOT_KEYS, _slots_of(frequency)) if taken]
    if not on:
        return ""
    p = t["pattern"]
    times = p["times"][str(len(on))]
    # The time said last (or alone) carries the postposition: "सुबह और रात को", "ਸਵੇਰੇ ਅਤੇ ਦੁਪਹਿਰ ਨੂੰ".
    last = p["last"][on[-1]]
    if len(on) == 1:
        return f"{times}, {last}"
    words = [p["slot"][key] for key in on[:-1]]
    return f"{times}, {', '.join(words)} {p['and']} {last}"


def duration_text(item: RxItem, lang: str = "en") -> str:
    """Short "3 days" label in English, Hindi, Punjabi or Marathi."""
    if item.duration_days:
        n, kind = item.duration_days, "days"
    elif item.duration_weeks:
        n, kind = item.duration_weeks, "weeks"
    else:
        return ""
    if lang == "en":
        unit = kind[:-1] if n == 1 else kind
        return f"{n} {unit}"
    return _t(lang)[f"unit_{kind}"].replace("{n}", str(n))


def explain_item(item: RxItem, lang: str = "hi") -> str:
    """One sentence for a single RxItem in the patient's language."""
    t = _t(lang)
    form = t["form"].get(item.form, item.form)
    count = t["count"].get(item.dose_count, item.dose_count)

    name_part = item.medicine
    if item.strength:
        name_part = f"{name_part} {item.strength}"

    parts: list[str] = [f"{name_part} {t['of']} {count} {form}"]
    freq = frequency_text(item.frequency, lang)
    if freq:
        parts.append(freq)
    if item.timing and t["timing"].get(item.timing):
        parts.append(t["timing"][item.timing])
    if item.duration_days:
        parts.append(t["duration_days"].replace("{n}", str(item.duration_days)))
    elif item.duration_weeks:
        parts.append(t["duration_weeks"].replace("{n}", str(item.duration_weeks)))
    return ", ".join(parts) + t.get("stop", "।")


def explain_items(items: list[RxItem], lang: str = "hi") -> str:
    """Full explanation as sentences."""
    return " ".join(explain_item(i, lang) for i in items if i is not None)


def timing_text(code: str, lang: str = "hi") -> str:
    return _t(lang)["timing"].get(code, "") if code else ""


def follow_up_text(days: int | None, lang: str = "hi") -> str:
    if not days:
        return ""
    return _t(lang)["follow_up"].replace("{n}", str(days))
