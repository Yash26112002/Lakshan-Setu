"""Doctor ↔ patient questions during the consult.

Deterministic, no network: loads the question and advice templates from
data/consult/*.json and turns a patient's spoken answer into a code where it can.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any, Optional

from rapidfuzz import fuzz

from ..paths import DATA_DIR
from .normalise import normalise

YES_NO_OPTIONS: list[dict[str, str]] = [
    {"code": "yes", "label_hi": "हाँ", "label_pa": "ਹਾਂ", "label_mr": "होय", "label_en": "Yes", "icon": "check"},
    {"code": "no", "label_hi": "नहीं", "label_pa": "ਨਹੀਂ", "label_mr": "नाही", "label_en": "No", "icon": "x"},
]

# Negations are checked first: "नहीं होता" must read as "no".
_NO_WORDS = {"नहीं", "नही", "ना", "न", "नइ", "नी", "कोनी", "कोन्या", "मत", "no", "nahi", "nahin", "na",
            # Punjabi
            "ਨਹੀਂ", "ਨਹੀ", "ਨਾ", "ਨਈਂ", "ਨਹੀਂਂ",
            # Marathi
            "नाही", "नाहीत", "नाहीये", "नको", "नव्हे", "नव्हता", "नव्हती"}
_YES_WORDS = {
    "हाँ", "हां", "हा", "हाँजी", "जी", "हम्म", "बिल्कुल", "सही", "है", "हैं", "होता", "होती",
    "आता", "आती", "आवे", "से", "yes", "haan", "han", "ha", "ji",
    # Punjabi
    "ਹਾਂ", "ਹਾਂਜੀ", "ਜੀ", "ਹੈ", "ਹਨ", "ਹੁੰਦਾ", "ਹੁੰਦੀ", "ਆਉਂਦਾ", "ਆਉਂਦੀ", "ਬਿਲਕੁਲ", "ਠੀਕ",
    # Marathi
    "होय", "हो", "आहे", "आहेत", "होतो", "होते", "येतो", "येते", "होतं", "बरोबर",
}


@lru_cache(maxsize=1)
def load_question_templates() -> list[dict[str, Any]]:
    path = DATA_DIR / "consult" / "questions.json"
    if not path.exists():
        return []
    items = json.loads(path.read_text(encoding="utf-8"))
    for q in items:
        if q.get("kind") == "yes_no":
            q["options"] = YES_NO_OPTIONS
        q.setdefault("options", [])
    return items


@lru_cache(maxsize=1)
def load_advice() -> list[dict[str, str]]:
    path = DATA_DIR / "consult" / "advice.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def question_template(template_id: str) -> Optional[dict[str, Any]]:
    return next((q for q in load_question_templates() if q["id"] == template_id), None)


def _tokens(text: str) -> list[str]:
    clean = re.sub(r"[,।.!?]", " ", text.lower())
    return [t for t in clean.split() if t]


def resolve_answer(kind: str, options: list[dict[str, Any]], text: str) -> Optional[str]:
    """Map a spoken answer to an option code. None means 'keep it as free text'."""
    if not text.strip() or kind == "free":
        return None

    if kind == "yes_no":
        toks = _tokens(text)
        if any(t in _NO_WORDS for t in toks):
            return "no"
        if any(t in _YES_WORDS for t in toks):
            return "yes"
        return None

    # choice: best fuzzy match of an option label inside the answer
    norm = normalise(text, apply_dialect=True).normalised
    scored: list[tuple[float, str]] = []
    for opt in options:
        # A patient may answer in Hindi, Haryanvi, Punjabi or Marathi: compare with every label.
        best = 0.0
        for key in ("label_hi", "label_pa", "label_mr"):
            label = normalise(opt.get(key, ""), apply_dialect=True).normalised
            if label:
                best = max(best, fuzz.partial_ratio(label, norm))
        scored.append((best, opt["code"]))
    scored.sort(reverse=True)
    if scored and scored[0][0] >= 85 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 5):
        return scored[0][1]
    return None


def option_label(options: list[dict[str, Any]], code: str, lang: str = "en") -> str:
    """An option's label in English, Punjabi, Marathi, or Hindi (also used for Haryanvi)."""
    opt = next((o for o in options if o.get("code") == code), None)
    if not opt:
        return code
    if lang == "en":
        return str(opt.get("label_en") or code)
    if lang == "pa" and opt.get("label_pa"):
        return str(opt["label_pa"])
    if lang == "mr" and opt.get("label_mr"):
        return str(opt["label_mr"])
    return str(opt.get("label_hi") or code)
