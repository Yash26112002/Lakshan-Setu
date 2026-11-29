"""Step 2: slot-based lexicon matching (lexicon v2).

data/lexicon/concepts.json   one entry per symptom, language-neutral
data/lexicon/packs/<l>.json  words per language; each item is a list of slots of synonyms

A concept is found when one word from every slot appears within `window` tokens. Words are
matched one at a time with rapidfuzz (>= 85, and words under 5 code points must match exactly).
A negation word right next to the span marks the concept as denied.
"""
from __future__ import annotations

import itertools
import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz, process

from .modifiers import chain_for, clause_breakers, modifier_tokens, negation_words
from .normalise import LEXICON_DIR, NormalisedText, normalise

log = logging.getLogger(__name__)


class LexiconError(ValueError):
    """A pack would turn an everyday word into a symptom. The app refuses to start."""

_EVAL_DIR = LEXICON_DIR.parent / "eval"

WORD_THRESHOLD = 85.0
MIN_FUZZY_LEN = 5          # shorter words must match exactly
NEGATION_REACH = 2         # tokens before / after the span searched for a negation word
_MAX_COMBINATIONS = 400


@dataclass(frozen=True)
class Concept:
    id: str
    label_en: str
    system: str
    may_mean: tuple[str, ...]


@dataclass(frozen=True)
class Entry:
    key: str                                   # "<concept>#<n>" for debugging
    concept: str
    slots: tuple[tuple[tuple[str, ...], ...], ...]   # slot -> synonym -> tokens
    window: int
    ordered: bool
    negatable: bool
    verified: bool
    exact: bool = False        # no fuzzy matching: only the listed spellings count


@dataclass(frozen=True)
class LexiconMatch:
    concept_id: str
    label_en: str
    may_mean: tuple[str, ...]      # labels of what this could also mean (for the doctor only)
    patient_words: str
    span: tuple[int, int]          # (orig_start, orig_end)
    token_span: tuple[int, int]    # (tok_start, tok_end)
    negated: bool
    verified: bool
    score: float

    @property
    def phrase_id(self) -> str:
        return self.concept_id

    @property
    def symptom_code(self) -> str:
        return self.concept_id

    @property
    def ambiguous(self) -> bool:
        return bool(self.may_mean)


@lru_cache(maxsize=1)
def load_concepts() -> dict[str, Concept]:
    path = LEXICON_DIR / "concepts.json"
    if not path.exists():
        return {}
    items = json.loads(path.read_text(encoding="utf-8"))
    return {
        i["id"]: Concept(i["id"], i["label_en"], i.get("system", "general"), tuple(i.get("may_mean", [])))
        for i in items
    }


def concept_label(concept_id: str) -> str:
    c = load_concepts().get(concept_id)
    return c.label_en if c else concept_id.replace("_", " ").capitalize()


def may_mean_labels(concept_id: str) -> list[str]:
    c = load_concepts().get(concept_id)
    return [concept_label(m) for m in c.may_mean] if c else []


# ── Index ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class _Index:
    entries: tuple[Entry, ...]
    by_word: dict[str, tuple[tuple[int, int, int], ...]]   # first word -> (entry, slot, synonym)
    fuzzy_words: tuple[str, ...]                            # first words long enough to fuzzy match


def _chain_words(folder: Path, language: str, suffix: str = ".json") -> list[str]:
    out: list[str] = []
    for name in chain_for(language):
        path = folder / f"{name}{suffix}"
        if path.exists():
            out.extend(json.loads(path.read_text(encoding="utf-8")))
    return out


@lru_cache(maxsize=8)
def stopwords(language: str) -> frozenset[str]:
    """Everyday words (pronouns, auxiliaries, time and place words) that are never a symptom."""
    dialect = language == "hr"
    words = _chain_words(LEXICON_DIR / "stopwords", language)
    return frozenset(t for w in words for t in normalise(w, apply_dialect=dialect).tokens)


@lru_cache(maxsize=8)
def everyday_tokens(language: str) -> frozenset[str]:
    """Every word of the no-symptom sentences in data/eval/everyday_<language>.jsonl."""
    dialect = language == "hr"
    out: set[str] = set()
    for name in chain_for(language):
        path = _EVAL_DIR / f"everyday_{name}.jsonl"
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.update(normalise(json.loads(line)["sentence"], apply_dialect=dialect).tokens)
    return frozenset(out)


def _check_item(pack: str, concept: str, slots: list[tuple[tuple[str, ...], ...]], language: str) -> None:
    """Refuse packs where an everyday word alone can create a symptom."""
    stop = stopwords(language)
    singles = lambda slot: [syn[0] for syn in slot if len(syn) == 1]  # noqa: E731  (lone words only)
    if len(slots) == 1:
        everyday = everyday_tokens(language)
        for w in singles(slots[0]):
            if w in stop:
                raise LexiconError(f"{pack}.json: {concept}: stopword {w!r} is a single-word symptom")
            if w in everyday:
                raise LexiconError(f"{pack}.json: {concept}: {w!r} appears in an everyday sentence")
    else:
        # A stopword may only sit in a later slot, after a body-part slot has been matched.
        for w in singles(slots[0]):
            if w in stop:
                raise LexiconError(f"{pack}.json: {concept}: stopword {w!r} in the first (body-part) slot")


def _read_pack(name: str) -> list[dict[str, Any]]:
    path = LEXICON_DIR / "packs" / f"{name}.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=8)
def _index(language: str) -> _Index:
    dialect = language == "hr"
    concepts = load_concepts()
    entries: list[Entry] = []
    for pack_name in chain_for(language):
        for n, item in enumerate(_read_pack(pack_name)):
            concept = item["concept"]
            if concept not in concepts:
                log.warning("pack %s: unknown concept %r", pack_name, concept)
                continue
            slots = []
            for slot in item["slots"]:
                syns = []
                for word in slot:
                    toks = tuple(normalise(word, apply_dialect=dialect).tokens)
                    if toks and toks not in syns:
                        syns.append(toks)
                if syns:
                    slots.append(tuple(syns))
            if not slots:
                continue
            _check_item(pack_name, concept, slots, language)
            width = sum(max(len(s) for s in slot) for slot in slots)
            entries.append(
                Entry(
                    key=f"{concept}#{n}",
                    concept=concept,
                    slots=tuple(slots),
                    window=max(int(item.get("window", 4)), width),
                    ordered=bool(item.get("ordered", False)),
                    negatable=bool(item.get("negatable", True)),
                    verified=bool(item.get("verified", False)),
                    exact=bool(item.get("exact", False)),
                )
            )

    by_word: dict[str, list[tuple[int, int, int]]] = {}
    for ei, e in enumerate(entries):
        for si, slot in enumerate(e.slots):
            for yi, syn in enumerate(slot):
                by_word.setdefault(syn[0], []).append((ei, si, yi))
    fuzzy = tuple(w for w in by_word if len(w) >= MIN_FUZZY_LEN)
    return _Index(tuple(entries), {w: tuple(r) for w, r in by_word.items()}, fuzzy)


def _word_score(token: str, word: str) -> float:
    """Similarity 0-100 of one patient token against one lexicon word."""
    if token == word:
        return 100.0
    if len(token) < MIN_FUZZY_LEN or len(word) < MIN_FUZZY_LEN:
        return 0.0
    score = fuzz.ratio(token, word)
    return score if score >= WORD_THRESHOLD else 0.0


# ── Matching ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class _Hit:
    start: int
    end: int
    score: float


def _find_hits(tokens: list[str], idx: _Index) -> dict[tuple[int, int], list[_Hit]]:
    """(entry, slot) -> every place in the text where one of that slot's words occurs."""
    hits: dict[tuple[int, int], list[_Hit]] = {}
    n = len(tokens)
    for pos, tok in enumerate(tokens):
        words: dict[str, float] = {}
        if tok in idx.by_word:
            words[tok] = 100.0
        if len(tok) >= MIN_FUZZY_LEN and idx.fuzzy_words:
            for word, score, _ in process.extract(
                tok, idx.fuzzy_words, scorer=fuzz.ratio, score_cutoff=WORD_THRESHOLD, limit=None
            ):
                words.setdefault(word, float(score))
        for word, first_score in words.items():
            for ei, si, yi in idx.by_word[word]:
                if idx.entries[ei].exact and word != tok:
                    continue
                syn = idx.entries[ei].slots[si][yi]
                if pos + len(syn) > n:
                    continue
                total = first_score
                for k in range(1, len(syn)):
                    s = 100.0 if tokens[pos + k] == syn[k] else (0.0 if idx.entries[ei].exact else _word_score(tokens[pos + k], syn[k]))
                    if not s:
                        total = 0.0
                        break
                    total += s
                if total:
                    hits.setdefault((ei, si), []).append(_Hit(pos, pos + len(syn), total / len(syn)))
    return hits


def _best_span(
    entry: Entry, per_slot: list[list[_Hit]], skip: list[bool], breaker: list[bool]
) -> tuple[int, int, float] | None:
    """Tightest span with one hit per slot, within the entry's window.

    Modifier words (duration, severity, "से") between the hits do not count toward the window,
    and a clause breaker ("लेकिन", "ਪਰ") between them rules the combination out."""
    best: tuple[int, float, int, int] | None = None
    combos = itertools.islice(itertools.product(*per_slot), _MAX_COMBINATIONS)
    for combo in combos:
        used: set[int] = set()
        ok = True
        for h in combo:
            cells = set(range(h.start, h.end))
            if used & cells:
                ok = False
                break
            used |= cells
        if not ok:
            continue
        if entry.ordered and any(a.start >= b.start for a, b in zip(combo, combo[1:])):
            continue
        start = min(h.start for h in combo)
        end = max(h.end for h in combo)
        gap = [i for i in range(start, end) if i not in used]
        if any(breaker[i] for i in gap):
            continue
        length = (end - start) - sum(1 for i in gap if skip[i])
        if length > entry.window:
            continue
        score = sum(h.score for h in combo) / len(combo)
        key = (length, -score, start, end)
        if best is None or key < (best[0], -best[1], best[2], best[3]):
            best = (length, score, start, end)
    if best is None:
        return None
    return best[2], best[3], best[1]


def match_phrases(text: str | NormalisedText, language: str = "hi") -> list[LexiconMatch]:
    """Find concepts in `text` for a patient speaking `language` (hi | hr | pa)."""
    norm = normalise(text, apply_dialect=language == "hr") if isinstance(text, str) else text
    tokens = norm.tokens
    if not tokens:
        return []

    idx = _index(language)
    if not idx.entries:
        return []
    concepts = load_concepts()

    mods, breakers = modifier_tokens(language), clause_breakers(language)
    skip = [t in mods or t.isdigit() for t in tokens]
    breaker = [t in breakers for t in tokens]

    hits = _find_hits(tokens, idx)
    by_entry: dict[int, dict[int, list[_Hit]]] = {}
    for (ei, si), lst in hits.items():
        by_entry.setdefault(ei, {})[si] = lst

    candidates: list[tuple[int, float, int, int, Entry]] = []
    for ei, slot_hits in by_entry.items():
        entry = idx.entries[ei]
        if len(slot_hits) < len(entry.slots):
            continue
        span = _best_span(entry, [slot_hits[si] for si in range(len(entry.slots))], skip, breaker)
        if span:
            start, end, score = span
            candidates.append((end - start, score, start, end, entry))

    # Longer span first, then higher score, then earlier.
    candidates.sort(key=lambda c: (-c[0], -c[1], c[2]))

    taken: set[int] = set()
    chosen: list[tuple[int, int, float, Entry]] = []
    seen_concepts: set[str] = set()
    for length, score, start, end, entry in candidates:
        cells = set(range(start, end))
        if taken & cells or entry.concept in seen_concepts:
            continue
        taken |= cells
        seen_concepts.add(entry.concept)
        chosen.append((start, end, score, entry))

    negs = negation_words(language)
    matches: list[LexiconMatch] = []
    for start, end, score, entry in chosen:
        negated = False
        if entry.negatable and negs:
            # Look a couple of words either side, but not across a clause breaker.
            near = []
            for i in range(start - 1, max(0, start - NEGATION_REACH) - 1, -1):
                if breaker[i]:
                    break
                near.append(i)
            for i in range(end, min(len(tokens), end + NEGATION_REACH)):
                if breaker[i]:
                    break
                near.append(i)
            # A negation word that belongs to another match is part of that symptom, not ours.
            owned = {i for s, e, _, _ in chosen for i in range(s, e)}
            negated = any(tokens[i] in negs and i not in owned for i in near)
        o_start, o_end = norm.orig_span_for_token_range(start, end)
        concept = concepts[entry.concept]
        matches.append(
            LexiconMatch(
                concept_id=entry.concept,
                label_en=concept.label_en,
                may_mean=tuple(may_mean_labels(entry.concept)),
                patient_words=norm.original[o_start:o_end],
                span=(o_start, o_end),
                token_span=(start, end),
                negated=negated,
                verified=entry.verified,
                score=round(score, 1),
            )
        )
    matches.sort(key=lambda m: m.span[0])
    return matches
