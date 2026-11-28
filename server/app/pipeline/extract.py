"""Step 3: Extract duration, pattern, severity, and body side near a match."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .normalise import normalise

_HINDI_NUMBERS: dict[str, str] = {
    "एक": "1",
    "दो": "2",
    "तीन": "3",
    "चार": "4",
    "पाँच": "5",
    "पांच": "5",
    "छह": "6",
    "छे": "6",
    "सात": "7",
    "आठ": "8",
    "नौ": "9",
    "दस": "10",
    "डेढ़": "1.5",
    "ढाई": "2.5",
}

_UNIT_MAP: dict[str, tuple[str, str]] = {
    "दिन": ("day", "days"),
    "हफ़्ते": ("week", "weeks"),
    "हफ्ते": ("week", "weeks"),
    "सप्ताह": ("week", "weeks"),
    "महीने": ("month", "months"),
    "महीना": ("month", "months"),
    "साल": ("year", "years"),
    "बरस": ("year", "years"),
}

_NUM_PATTERN = "|".join(re.escape(k) for k in _HINDI_NUMBERS)
_UNIT_PATTERN = "|".join(re.escape(k) for k in _UNIT_MAP)
_DURATION_RE = re.compile(
    rf"(\d+(?:\.\d+)?|{_NUM_PATTERN})\s+({_UNIT_PATTERN})(?:\s+(?:से|तै|ते))?"
)


@dataclass(frozen=True)
class ExtractedDetails:
    duration: Optional[str] = None
    pattern: Optional[str] = None
    severity: Optional[str] = None
    side: Optional[str] = None


def _window_text(text: str, span: Optional[tuple[int, int]], radius: int = 80) -> str:
    if span is None:
        return text
    s = max(0, span[0] - radius)
    e = min(len(text), span[1] + radius)
    return text[s:e]


def extract_duration(text: str) -> Optional[str]:
    # Use apply_dialect=False so postposition "से" is not turned into verb "है".
    raw_norm = normalise(text, apply_dialect=False).normalised

    if re.search(r"(?:आज\s+)?सुबह\s+(?:से|तै|ते)", raw_norm):
        return "since this morning"
    if re.search(r"परसों\s+(?:से|तै|ते)", raw_norm):
        return "since day before yesterday"
    if re.search(r"कल\s+(?:से|तै|ते)", raw_norm):
        return "since yesterday"

    m = _DURATION_RE.search(raw_norm)
    if m:
        raw_num, raw_unit = m.group(1), m.group(2)
        num_str = _HINDI_NUMBERS.get(raw_num, raw_num)
        singular, plural = _UNIT_MAP[raw_unit]
        unit_en = singular if num_str == "1" else plural
        return f"{num_str} {unit_en}"

    return None


def extract_pattern(text: str) -> Optional[str]:
    # Check both raw tokens (for "कदे") and normalised ("कभी")
    raw_norm = normalise(text, apply_dialect=False).normalised
    dial_norm = normalise(text, apply_dialect=True).normalised

    on_and_off_markers = ("कदे", "कभी कभी", "कभी-कभी", "रुक रुक", "आता जाता")
    constant_markers = ("हमेशा", "लगातार", "बराबर", "हर वक्त")

    for marker in on_and_off_markers:
        if marker in raw_norm or marker in dial_norm:
            return "on and off"
    for marker in constant_markers:
        if marker in raw_norm or marker in dial_norm:
            return "constant"
    return None


def extract_severity(text: str) -> Optional[str]:
    raw_norm = normalise(text, apply_dialect=False).normalised
    dial_norm = normalise(text, apply_dialect=True).normalised

    severe_markers = ("बहुत", "घणा", "घणी", "तेज़", "तेज", "ज़्यादा", "ज्यादा")
    for marker in severe_markers:
        if marker in raw_norm or marker in dial_norm:
            return "severe"
    return None


def extract_side(text: str) -> Optional[str]:
    norm_str = normalise(text).normalised

    left_markers = ("बाएँ", "बाएं", "बायाँ", "बायां", "उल्टे")
    right_markers = ("दाएँ", "दाएं", "दायाँ", "दायां", "सीधे")

    for marker in left_markers:
        if marker in norm_str:
            return "left"
    for marker in right_markers:
        if marker in norm_str:
            return "right"
    return None


def extract_details(text: str, span: Optional[tuple[int, int]] = None) -> ExtractedDetails:
    snippet = _window_text(text, span)
    return ExtractedDetails(
        duration=extract_duration(snippet),
        pattern=extract_pattern(snippet),
        severity=extract_severity(snippet),
        side=extract_side(snippet),
    )
