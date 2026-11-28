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
    matches = match_phrases(sentence, "hr")
    assert len(matches) == 1
    assert matches[0].concept_id == "matha_bhannana"

    details = extract_details(sentence, matches[0].span, "hr")
    assert details.pattern == "on and off"


def test_pattern_constant() -> None:
    assert extract_details("लगातार बदन टूट रया से", None, "hr").pattern == "constant"


def test_severity_and_side() -> None:
    details = extract_details("बाएँ हाथ में घणा दर्द है", None, "hr")
    assert details.side == "left"
    assert details.severity == "severe"


def test_punjabi_modifiers() -> None:
    d = extract_details("ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਬਹੁਤ ਦਰਦ ਹੈ, ਕਦੇ ਕਦੇ", None, "pa")
    assert d.duration == "3 days"
    assert d.severity == "severe"
    assert d.pattern == "on and off"
    assert extract_details("ਕੱਲ੍ਹ ਤੋਂ ਬੁਖ਼ਾਰ ਹੈ", None, "pa").duration == "since yesterday"


def test_mild_severity_and_hyphenated_pattern() -> None:
    assert extract_details("थोड़ा दर्द है").severity == "mild"
    assert extract_details("कभी-कभी चक्कर आता है").pattern == "on and off"
