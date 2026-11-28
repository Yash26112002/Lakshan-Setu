"""Step 1: Unicode clean-up, Haryanvi -> standard Hindi, Roman variants, with span mapping."""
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
_LEXICON_DIR = next((p for p in _CANDIDATE_LEXICONS if p.exists()), _CANDIDATE_LEXICONS[0])

# Nukta (\u093c) removal and chandrabindu (\u0901) -> anusvara (\u0902)
_CHAR_REPLACEMENTS = str.maketrans({
    "\u0901": "\u0902",  # ँ -> ं
    "\u093c": "",        # nukta
})

# Keep Devanagari (\u0900-\u097f), ASCII word chars, and whitespace
_PUNCT_RE = re.compile(r"[^\u0900-\u097fa-zA-Z0-9\s]")
_TOKEN_RE = re.compile(r"\S+")


@dataclass(frozen=True)
class TokenSpan:
    text: str
    orig_start: int
    orig_end: int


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
        s = self.token_orig_spans[start_idx][0]
        e = self.token_orig_spans[end_idx - 1][1]
        return (s, e)


@lru_cache(maxsize=1)
def load_dialect_map() -> dict[str, str]:
    path = _LEXICON_DIR / "dialect_normalise.json"
    if not path.exists():
        return {}
    raw: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    return {_clean_token(k): _clean_token(v) for k, v in raw.items()}


def _clean_token(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    s = s.translate(_CHAR_REPLACEMENTS)
    s = _PUNCT_RE.sub("", s)
    return s.lower().strip()


def normalise(text: str, apply_dialect: bool = True) -> NormalisedText:
    """Normalise `text` while keeping exact character spans back to `text`."""
    dialect_map = load_dialect_map() if apply_dialect else {}

    raw_tokens: list[TokenSpan] = []
    for m in _TOKEN_RE.finditer(text):
        cleaned = _clean_token(m.group(0))
        if cleaned:
            raw_tokens.append(TokenSpan(text=cleaned, orig_start=m.start(), orig_end=m.end()))

    norm_tokens: list[str] = []
    orig_spans: list[tuple[int, int]] = []

    i = 0
    n = len(raw_tokens)
    while i < n:
        # Try 2-word dialect replacement first (e.g., "होवे है" -> "होता है")
        if i + 1 < n:
            bigram = f"{raw_tokens[i].text} {raw_tokens[i + 1].text}"
            if bigram in dialect_map:
                rep_words = dialect_map[bigram].split()
                span = (raw_tokens[i].orig_start, raw_tokens[i + 1].orig_end)
                for rw in rep_words:
                    norm_tokens.append(rw)
                    orig_spans.append(span)
                i += 2
                continue

        word = raw_tokens[i].text
        rep = dialect_map.get(word, word)
        span = (raw_tokens[i].orig_start, raw_tokens[i].orig_end)
        for rw in rep.split():
            norm_tokens.append(rw)
            orig_spans.append(span)
        i += 1

    return NormalisedText(
        original=text,
        normalised=" ".join(norm_tokens),
        tokens=norm_tokens,
        token_orig_spans=orig_spans,
    )
