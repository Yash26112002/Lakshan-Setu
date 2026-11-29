"""Per-language modifier words: negation, severity, pattern, numbers, duration units.

Haryanvi (hr) loads the Hindi file first and its own file on top. Every word goes through the
same normaliser as patient text, so spelling variants (nukta, chandrabindu) line up.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from .normalise import LEXICON_DIR, clean_token

# Which files are read for each patient language, in order.
CHAIN: dict[str, tuple[str, ...]] = {
    "hi": ("hi",),
    "hr": ("hi", "hr"),
    "pa": ("pa",),
    "mr": ("mr",),
}


def chain_for(language: str) -> tuple[str, ...]:
    return CHAIN.get(language, CHAIN["hi"])


def _words(value: str) -> tuple[str, ...]:
    """One modifier written as text -> its normalised tokens."""
    from .normalise import normalise

    return tuple(normalise(value).tokens)


def _merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    for key, val in extra.items():
        if isinstance(val, list):
            base[key] = list(base.get(key, [])) + [v for v in val if v not in base.get(key, [])]
        elif isinstance(val, dict):
            cur = base.get(key, {})
            if not isinstance(cur, dict):
                cur = {}
            base[key] = _merge(dict(cur), val)
        else:
            base[key] = val
    return base


@lru_cache(maxsize=8)
def load_modifiers(language: str) -> dict[str, Any]:
    """Raw merged modifier JSON for a patient language."""
    merged: dict[str, Any] = {}
    for name in chain_for(language):
        path = LEXICON_DIR / "modifiers" / f"{name}.json"
        if path.exists():
            merged = _merge(merged, json.loads(path.read_text(encoding="utf-8")))
    return merged


@lru_cache(maxsize=8)
def negation_words(language: str) -> frozenset[str]:
    return frozenset(clean_token(w) for w in load_modifiers(language).get("negation", []))


@lru_cache(maxsize=8)
def phrase_groups(language: str, key: str) -> dict[str, tuple[tuple[str, ...], ...]]:
    """A {label: [phrase, ...]} section of the modifier file as {label: (token tuples)}."""
    section = load_modifiers(language).get(key, {})
    return {label: tuple(_words(p) for p in phrases) for label, phrases in section.items()}


@lru_cache(maxsize=8)
def number_words(language: str) -> dict[str, str]:
    return {clean_token(k): str(v) for k, v in load_modifiers(language).get("numbers", {}).items()}


@lru_cache(maxsize=8)
def unit_words(language: str) -> dict[str, tuple[str, str]]:
    return {clean_token(k): (v[0], v[1]) for k, v in load_modifiers(language).get("units", {}).items()}


@lru_cache(maxsize=8)
def clause_breakers(language: str) -> frozenset[str]:
    """Words that start a new clause ("लेकिन", "ਪਰ"): a symptom match may not span one."""
    return frozenset(clean_token(w) for w in load_modifiers(language).get("clause_breakers", []))


@lru_cache(maxsize=8)
def modifier_tokens(language: str) -> frozenset[str]:
    """Words that describe a symptom (duration, numbers, units, severity, "से") and so do not
    count toward how far apart a body word and a pain word are."""
    mods = load_modifiers(language)
    out: set[str] = {clean_token(w) for w in mods.get("since", [])}
    out |= set(number_words(language)) | set(unit_words(language))
    for phrases in mods.get("relative_attached", {}).values():
        for p in phrases:
            out.update(_words(p))
    for phrases in mods.get("severity", {}).values():
        for p in phrases:
            out.update(_words(p))
    return frozenset(out)
