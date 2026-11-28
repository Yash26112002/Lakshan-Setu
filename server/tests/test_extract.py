"""Tests for pipeline step 3 (extract)."""
from __future__ import annotations

from app.pipeline.extract import extract_details
from app.pipeline.lexicon import match_phrases


def test_duration_two_weeks() -> None:
    d = extract_details("दो हफ़्ते से बुखार है")
    assert d.duration == "2 weeks"


def test_duration_relative_phrases() -> None:
    assert extract_details("कल से सिर दर्द है").duration == "since yesterday"
    assert extract_details("परसों से पेट में मरोड़").duration == "since day before yesterday"
    assert extract_details("आज सुबह से सीने में दर्द").duration == "since this morning"


def test_pattern_kade_and_matha_bhannana() -> None:
    sentence = "कदे माथा भन्ना आवे से"
    matches = match_phrases(sentence)
    assert len(matches) == 1
    assert matches[0].phrase_id == "matha_bhannana"

    details = extract_details(sentence, matches[0].span)
    assert details.pattern == "on and off"


def test_pattern_constant() -> None:
    assert extract_details("लगातार बदन टूट रया से").pattern == "constant"


def test_severity_and_side() -> None:
    details = extract_details("बाएँ हाथ में घणा दर्द है")
    assert details.side == "left"
    assert details.severity == "severe"
