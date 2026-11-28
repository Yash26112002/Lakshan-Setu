"""Step 1: Unicode clean-up, Haryanvi -> standard Hindi (hr only), with span mapping.

Tokens keep the exact character span they came from, because the doctor's highlighter
draws over the patient's own words.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_CANDIDATE_LEXICONS = [
    Path(__file__).parents[2] / "data" / "lexicon",
    Path(__file__).parents[3] / "data" / "lexicon",
]
LEXICON_DIR = next((p for p in _CANDIDATE_LEXICONS if p.exists()), _CANDIDATE_LEXICONS[0])

# Chandrabindu -> anusvara; Devanagari and Gurmukhi nukta dropped; zero-width joiners dropped;
# a few spelling variants folded together (see below).
_CHAR_REPLACEMENTS = str.maketrans({
    "\u0901": "\u0902",   # chandrabindu -> anusvara
    "\u093c": "",          # Devanagari nukta
    "\u0a3c": "",          # Gurmukhi nukta
    "\u200c": "",
    "\u200d": "",
    # Spelling variants that mean the same word (Haryanvi writes "\u0926\u0941\u0916\u0948", Hindi "\u0926\u0941\u0916\u0947";
    # Punjabi writes both "\u0a1c\u0a32\u0a23" and "\u0a1c\u0a32\u0a28"). Patient text and pack words go through this together.
    "\u0948": "\u0947",   # ै -> े
    "\u094c": "\u094b",   # ौ -> ो
    "\u0a23": "\u0a28",   # ਣ -> ਨ
    "\u0a33": "\u0a32",   # ਲ਼ -> ਲ
})

# A token is a run of Devanagari, Gurmukhi, Latin letters or digits. The danda (U+0964/0965),
# hyphens and every other punctuation mark end a token, so "कभी-कभी" is two tokens.
_TOKEN_RE = re.compile(r"[ऀ-ॣ०-ॿ਀-ੵ੷-੿‌‍a-zA-Z0-9]+")


@dataclass(frozen=True)
class NormalisedText:
    original: str
    normalised: str
    tokens: list[str]
    # For each token in `tokens`, (orig_start, orig_end) in `original`
    token_orig_spans: list[tuple[int, int]]

    def orig_span_for_token_range(self, start_idx: int, end_idx: int) -> tuple[int, int]:
        """Return (orig_start, orig_end) covering tokens[start_idx:end_idx]."""
        if not self.token_orig_spans or start_idx >= end_idx:
            return (0, 0)
        return (self.token_orig_spans[start_idx][0], self.token_orig_spans[end_idx - 1][1])


def clean_token(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    s = s.translate(_CHAR_REPLACEMENTS)
    return s.lower().strip()


@lru_cache(maxsize=1)
def load_dialect_map() -> dict[str, str]:
    """Haryanvi word -> standard Hindi word. Only used for language "hr"."""
    path = LEXICON_DIR / "dialect_hr.json"
    if not path.exists():
        return {}
    raw: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    return {clean_token(k): clean_token(v) for k, v in raw.items()}


def normalise(text: str, apply_dialect: bool = False) -> NormalisedText:
    """Normalise `text` while keeping exact character spans back to `text`.

    apply_dialect swaps Haryanvi words for Hindi ones. It is only for Haryanvi patients.
    """
    dialect_map = load_dialect_map() if apply_dialect else {}

    raw: list[tuple[str, int, int]] = []
    for m in _TOKEN_RE.finditer(text):
        cleaned = clean_token(m.group(0))
        if cleaned:
            raw.append((cleaned, m.start(), m.end()))

    norm_tokens: list[str] = []
    orig_spans: list[tuple[int, int]] = []

    i = 0
    n = len(raw)
    while i < n:
        # Two-word replacement first (e.g. "होवे है" -> "होता है").
        if i + 1 < n:
            bigram = f"{raw[i][0]} {raw[i + 1][0]}"
            if bigram in dialect_map:
                span = (raw[i][1], raw[i + 1][2])
                for rw in dialect_map[bigram].split():
                    norm_tokens.append(rw)
                    orig_spans.append(span)
                i += 2
                continue

        word, start, end = raw[i]
        for rw in dialect_map.get(word, word).split():
            norm_tokens.append(rw)
            orig_spans.append((start, end))
        i += 1

    return NormalisedText(
        original=text,
        normalised=" ".join(norm_tokens),
        tokens=norm_tokens,
        token_orig_spans=orig_spans,
    )
