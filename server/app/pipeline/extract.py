"""Step 3: Extract duration, pattern, severity and body side near a match.

The words themselves live in data/lexicon/modifiers/<language>.json, so Hindi, Haryanvi and
Punjabi share this code.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .modifiers import load_modifiers, number_words, phrase_groups, unit_words
from .normalise import clean_token, normalise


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


def _tokens(text: str) -> list[str]:
    # No dialect swap here: the postposition "से" must not turn into the verb "है".
    return normalise(text, apply_dialect=False).tokens


def _find(tokens: list[str], phrase: tuple[str, ...]) -> int:
    n = len(phrase)
    if n == 0:
        return -1
    for i in range(len(tokens) - n + 1):
        if tuple(tokens[i : i + n]) == phrase:
            return i
    return -1


def _first_label(language: str, key: str, tokens: list[str]) -> Optional[str]:
    for label, phrases in phrase_groups(language, key).items():
        if any(_find(tokens, p) >= 0 for p in phrases):
            return label
    return None


def _plain_number(tok: str) -> str:
    """A digit token as plain ASCII digits (also Devanagari digits: "३" -> "3")."""
    try:
        return str(int(tok))
    except ValueError:
        return tok


def extract_duration(text: str, language: str = "hi") -> Optional[str]:
    tokens = _tokens(text)
    since = {clean_token(w) for w in load_modifiers(language).get("since", [])}

    # "सुबह से", "कल से": a relative start.
    for label, phrases in phrase_groups(language, "relative").items():
        for p in phrases:
            i = _find(tokens, p)
            if i >= 0 and i + len(p) < len(tokens) and tokens[i + len(p)] in since:
                return label

    # Marathi glues "since" to the word ("सकाळपासून"): those forms stand alone.
    for label, phrases in phrase_groups(language, "relative_attached").items():
        if any(_find(tokens, p) >= 0 for p in phrases):
            return label

    numbers, units = number_words(language), unit_words(language)
    for i in range(len(tokens) - 1):
        tok, nxt = tokens[i], tokens[i + 1]
        if nxt not in units:
            continue
        if tok.isdigit() or tok in numbers:
            num = numbers.get(tok) or _plain_number(tok)
            singular, plural = units[nxt]
            return f"{num} {singular if num == '1' else plural}"
    return None


def extract_pattern(text: str, language: str = "hi") -> Optional[str]:
    return _first_label(language, "pattern", _tokens(text))


def extract_severity(text: str, language: str = "hi") -> Optional[str]:
    return _first_label(language, "severity", _tokens(text))


def extract_side(text: str, language: str = "hi") -> Optional[str]:
    return _first_label(language, "side", _tokens(text))


def extract_details(
    text: str, span: Optional[tuple[int, int]] = None, language: str = "hi"
) -> ExtractedDetails:
    snippet = _window_text(text, span)
    return ExtractedDetails(
        duration=extract_duration(snippet, language),
        pattern=extract_pattern(snippet, language),
        severity=extract_severity(snippet, language),
        side=extract_side(snippet, language),
    )
