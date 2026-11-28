"""Step 6: Pick the next follow-up question and resolve spoken/tapped answers."""
from __future__ import annotations

from typing import Optional

from .lexicon import PhraseEntry, load_phrases
from .normalise import normalise

MAX_FOLLOW_UPS_PER_SESSION = 2
_RED_FLAG_PHRASE_IDS = {"seene_mein_dard"}


def _phrase_by_id() -> dict[str, PhraseEntry]:
    return {p.id: p for p in load_phrases()}


def is_settled_by_context(
    entry: PhraseEntry,
    utterance_text: str,
    session_codes: set[str],
) -> bool:
    """Skip follow-up if the patient's own words already settle the ambiguity."""
    if entry.id == "seene_mein_dard":
        # Already has a red-flag companion symptom in session
        if session_codes & {"sweating", "breathlessness", "pain_to_left_arm_or_jaw"}:
            return True
        return False

    if len(entry.meanings) <= 1:
        return True

    # If the utterance already contains answer_keywords for exactly one meaning
    norm_str = normalise(utterance_text, apply_dialect=False).normalised
    dial_str = normalise(utterance_text, apply_dialect=True).normalised
    matched_codes: list[str] = []
    for m in entry.meanings:
        kws = m.get("answer_keywords", [])
        if any(kw.lower() in norm_str or kw.lower() in dial_str for kw in kws):
            matched_codes.append(m["code"])
    return len(matched_codes) == 1


def pick_next_follow_up(
    candidate_phrase_ids: list[str],
    asked_phrase_ids: set[str],
    total_asked_count: int,
    utterance_text: str,
    session_codes: set[str],
) -> Optional[PhraseEntry]:
    """Choose at most 1 follow-up phrase respecting max=2 and no repeats."""
    if total_asked_count >= MAX_FOLLOW_UPS_PER_SESSION:
        return None

    by_id = _phrase_by_id()
    eligible: list[PhraseEntry] = []
    for pid in candidate_phrase_ids:
        if pid in asked_phrase_ids:
            continue
        entry = by_id.get(pid)
        if not entry or not entry.follow_up:
            continue
        if is_settled_by_context(entry, utterance_text, session_codes):
            continue
        eligible.append(entry)

    if not eligible:
        return None

    # Red-flag-related questions go first
    eligible.sort(key=lambda e: (0 if e.id in _RED_FLAG_PHRASE_IDS else 1))
    return eligible[0]


def resolve_follow_up_answer(
    phrase_id: str,
    text: Optional[str] = None,
    code: Optional[str] = None,
) -> Optional[str]:
    """Resolve a tapped option code or spoken answer into a symptom code.

    Returns None on tie or no keyword hit so the UI keeps the card on screen.
    """
    by_id = _phrase_by_id()
    entry = by_id.get(phrase_id)
    if not entry or not entry.follow_up:
        return code

    valid_codes = {opt["code"] for opt in entry.follow_up.get("options", [])}
    if code and code in valid_codes:
        return code

    if not text:
        return None

    raw_norm = normalise(text, apply_dialect=False).normalised
    dial_norm = normalise(text, apply_dialect=True).normalised
    combined = f"{raw_norm} {dial_norm}"

    scores: dict[str, int] = {}

    # 1) Check answer_keywords on meanings
    for m in entry.meanings:
        c = m["code"]
        hits = sum(1 for kw in m.get("answer_keywords", []) if kw.lower() in combined)
        if hits:
            scores[c] = scores.get(c, 0) + hits

    # 2) Special keyword mapping for red-flag follow-up options (e.g., seene_mein_dard)
    if entry.id == "seene_mein_dard":
        special_kws = {
            "sweating": ["पसीना", "पसीने", "pasina"],
            "breathlessness": ["साँस", "सांस", "दम", "saans"],
            "pain_to_left_arm_or_jaw": ["बाएँ", "बाएं", "हाथ", "जबड़े", "जबड़ा", "haath"],
            "chest_pain_only": ["नहीं", "कुछ नहीं", "कोई नहीं", "nahi"],
        }
        for c, kws in special_kws.items():
            hits = sum(1 for kw in kws if kw.lower() in combined)
            if hits:
                scores[c] = scores.get(c, 0) + hits

    if not scores:
        return None

    max_score = max(scores.values())
    top_codes = [c for c, s in scores.items() if s == max_score]
    if len(top_codes) != 1:
        return None  # Tie — keep card on screen for tap
    return top_codes[0]
