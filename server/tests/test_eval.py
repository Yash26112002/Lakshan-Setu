"""A lexicon edit that breaks matching fails here. Thresholds sit a little under today's scores."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from run_eval import EVAL_DIR, run_eval  # noqa: E402

# language -> minimum recall on the hand-written first-person sentences
SPEECH_MIN_RECALL = {"hi": 0.95, "hr": 0.95, "pa": 0.95, "mr": 0.95}
# The spreadsheet rows. The words were mined from these rows and only the hand-checked part
# of the mined words is loaded, so this is a regression guard, not a fair test.
DATASET_MIN_RECALL = {"hr": 0.65, "pa": 0.40, "mr": 0.40}


@pytest.fixture(scope="module")
def result() -> dict:
    return run_eval(write=False)


@pytest.mark.parametrize("lang", ["hi", "hr", "pa", "mr"])
def test_no_false_symptoms_on_everyday_sentences(result: dict, lang: str) -> None:
    """The first number: false symptoms per 100 ordinary sentences. It must be 0."""
    ev = result["languages"][lang]["everyday"]
    assert ev["rows"] >= 60
    assert ev["false_per_100"] == 0, ev["failing"]


@pytest.mark.parametrize("lang", ["hi", "hr", "pa", "mr"])
def test_complaints_wrapped_in_filler_words_give_only_the_listed_symptom(result: dict, lang: str) -> None:
    filler = result["languages"][lang]["filler"]
    assert filler["rows"] >= 10
    assert not filler["failing"], filler["failing"]


def test_eval_files_are_big_enough() -> None:
    count = lambda n: len([l for l in (EVAL_DIR / n).read_text(encoding="utf-8").splitlines() if l.strip()])  # noqa: E731
    for lang in ("hi", "hr", "pa", "mr"):
        assert count(f"{lang}_speech.jsonl") >= 25
    assert count("negatives.jsonl") >= 20
    for lang in ("hi", "hr", "pa", "mr"):
        assert count(f"everyday_{lang}.jsonl") >= 60
    assert count("test_sentences.jsonl") >= 30


@pytest.mark.parametrize("lang", sorted(SPEECH_MIN_RECALL))
def test_speech_recall(result: dict, lang: str) -> None:
    speech = result["languages"][lang]["speech"]
    assert speech["recall"] >= SPEECH_MIN_RECALL[lang], speech["failing"]
    assert speech["false_positives"] == 0, speech["failing"]


@pytest.mark.parametrize("lang", sorted(DATASET_MIN_RECALL))
def test_dataset_recall(result: dict, lang: str) -> None:
    assert result["languages"][lang]["dataset"]["recall"] >= DATASET_MIN_RECALL[lang]


@pytest.mark.parametrize("lang", ["hi", "hr", "pa", "mr"])
def test_negatives_match_nothing(result: dict, lang: str) -> None:
    neg = result["languages"][lang]["negatives"]
    assert neg["rows"] >= 5
    assert neg["false_positives"] == 0, neg["failing"]


def test_old_haryanvi_sentences_still_resolve(result: dict) -> None:
    assert result["summary"]["lakshan_setu_accuracy"] >= 0.9
