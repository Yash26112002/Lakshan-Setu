"""Tests for pipeline steps 1-2 (normalise & lexicon)."""
from __future__ import annotations

import pytest

from app.pipeline.lexicon import load_phrases, match_phrases
from app.pipeline.normalise import normalise


def test_every_phrase_matches_its_own_variants() -> None:
    phrases = load_phrases()
    assert len(phrases) >= 12
    for entry in phrases:
        for variant in entry.variants:
            matches = match_phrases(variant)
            matched_ids = [m.phrase_id for m in matches]
            assert entry.id in matched_ids, (
                f"Variant {variant!r} of {entry.id!r} did not match; got {matched_ids}"
            )


def test_haryanvi_matha_bhannana_preserves_original_words() -> None:
    sentence = "कदे माथा भन्ना आवे से"
    matches = match_phrases(sentence)
    assert len(matches) == 1
    m = matches[0]
    assert m.phrase_id == "matha_bhannana"
    assert m.needs_follow_up is True
    assert "माथा भन्ना आवे" in m.patient_words
    s, e = m.span
    assert sentence[s:e] == m.patient_words


def test_nukta_and_chandrabindu_unification() -> None:
    n1 = normalise("आँखों में तेज़ दर्द")
    n2 = normalise("आंखों में तेज दर्द")
    assert n1.normalised == n2.normalised


def test_non_overlapping_longest_match() -> None:
    sentence = "सीने में गैस का दर्द और साँस फूलना"
    matches = match_phrases(sentence)
    ids = [m.phrase_id for m in matches]
    assert "seene_mein_dard" in ids
    assert "saans_phoolna" in ids
    assert matches[0].span[1] <= matches[1].span[0]
