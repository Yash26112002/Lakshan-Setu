"""Step 2: Load data/lexicon, fuzzy-match phrases, return non-overlapping spans."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz

from .normalise import NormalisedText, normalise

_CANDIDATE_LEXICONS = [
    Path(__file__).parents[2] / "data" / "lexicon",
    Path(__file__).parents[3] / "data" / "lexicon",
]
_LEXICON_DIR = next((p for p in _CANDIDATE_LEXICONS if p.exists()), _CANDIDATE_LEXICONS[0])

MATCH_THRESHOLD = 85.0


@dataclass(frozen=True)
class PhraseEntry:
    id: str
    variants: list[str]
    normalised_variants: list[list[str]]  # each variant as list of normalised tokens
    meanings: list[dict[str, Any]]
    follow_up: dict[str, Any] | None
    verified: bool
    dialect: str


@dataclass(frozen=True)
class LexiconMatch:
    phrase_id: str
    patient_words: str
    span: tuple[int, int]       # (orig_start, orig_end)
    token_span: tuple[int, int] # (tok_start, tok_end) in NormalisedText
    symptom_code: str
    label_en: str
    needs_follow_up: bool
    verified: bool
    score: float


@lru_cache(maxsize=1)
def load_symptoms() -> dict[str, dict[str, Any]]:
    path = _LEXICON_DIR / "symptoms.json"
    if not path.exists():
        return {}
    items = json.loads(path.read_text(encoding="utf-8"))
    return {item["code"]: item for item in items}


@lru_cache(maxsize=1)
def load_phrases() -> list[PhraseEntry]:
    path = _LEXICON_DIR / "phrases.json"
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    entries: list[PhraseEntry] = []
    for item in raw:
        norm_vars = [normalise(v).tokens for v in item.get("variants", []) if normalise(v).tokens]
        entries.append(
            PhraseEntry(
                id=item["id"],
                variants=item.get("variants", []),
                normalised_variants=norm_vars,
                meanings=item.get("meanings", []),
                follow_up=item.get("follow_up"),
                verified=bool(item.get("verified", False)),
                dialect=item.get("dialect", "hindi"),
            )
        )
    return entries


def _symptom_label(code: str, symptoms: dict[str, dict[str, Any]]) -> str:
    if code in symptoms:
        return symptoms[code]["label"]
    return code.replace("_", " ").capitalize()


def match_phrases(
    text: str | NormalisedText,
    threshold: float = MATCH_THRESHOLD,
) -> list[LexiconMatch]:
    """Slide windows over normalised tokens, score with rapidfuzz, keep longest non-overlapping."""
    norm = normalise(text) if isinstance(text, str) else text
    tokens = norm.tokens
    if not tokens:
        return []

    phrases = load_phrases()
    symptoms = load_symptoms()

    candidates: list[tuple[int, float, int, int, PhraseEntry]] = []
    n_tokens = len(tokens)

    for entry in phrases:
        for var_tokens in entry.normalised_variants:
            w = len(var_tokens)
            if w == 0 or w > n_tokens:
                continue
            var_str = " ".join(var_tokens)
            for start in range(n_tokens - w + 1):
                end = start + w
                window_str = " ".join(tokens[start:end])
                score = fuzz.ratio(var_str, window_str)
                if score >= threshold:
                    candidates.append((w, score, start, end, entry))

    # Longest match first, then highest score, then earliest position
    candidates.sort(key=lambda c: (-c[0], -c[1], c[2]))

    used_indices: set[int] = set()
    matches: list[LexiconMatch] = []

    for w, score, start, end, entry in candidates:
        if any(idx in used_indices for idx in range(start, end)):
            continue
        used_indices.update(range(start, end))

        orig_start, orig_end = norm.orig_span_for_token_range(start, end)
        patient_words = norm.original[orig_start:orig_end]

        primary_code = entry.meanings[0]["code"] if entry.meanings else entry.id
        needs_follow_up = entry.follow_up is not None
        label_en = _symptom_label(primary_code, symptoms)
        if needs_follow_up and len(entry.meanings) > 1:
            label_en = f"{label_en}?"

        matches.append(
            LexiconMatch(
                phrase_id=entry.id,
                patient_words=patient_words,
                span=(orig_start, orig_end),
                token_span=(start, end),
                symptom_code=primary_code,
                label_en=label_en,
                needs_follow_up=needs_follow_up,
                verified=entry.verified,
                score=score,
            )
        )

    matches.sort(key=lambda m: m.span[0])
    return matches
