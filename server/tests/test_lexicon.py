"""Lexicon v2: normalisation, slot matching, negation, intents, and the old Haryanvi phrases."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from app.pipeline.extract import extract_details
from app.pipeline.intents import detect_intents
from app.pipeline.lexicon import LexiconMatch, _index, load_concepts, match_phrases
from app.pipeline.normalise import normalise

_REPO = Path(__file__).parents[2]
_LEGACY = json.loads((_REPO / "data" / "source" / "legacy_hr_variants.json").read_text(encoding="utf-8"))
# An old phrase may now land on a more precise concept.
_SAME = {
    "abdominal_cramps": {"abdominal_cramps", "abdominal_pain"},
    "dizziness": {"dizziness", "vertigo"},
    "one_sided_weakness": {"one_sided_weakness", "numbness"},
}


def _found(text: str, lang: str) -> dict[str, LexiconMatch]:
    return {m.concept_id: m for m in match_phrases(text, lang)}


def test_every_old_haryanvi_variant_still_matches() -> None:
    for item in _LEGACY:
        ok = _SAME.get(item["concept"], {item["concept"]})
        for variant in item["variants"]:
            got = {m.concept_id for m in match_phrases(variant, "hr")}
            assert got & ok, f"{variant!r} should find {item['concept']}, got {got}"


def test_every_pack_item_points_at_a_real_concept() -> None:
    concepts = load_concepts()
    for lang in ("hi", "hr", "pa", "mr"):
        for entry in _index(lang).entries:
            assert entry.concept in concepts
    for c in concepts.values():
        for m in c.may_mean:
            assert m in concepts, f"{c.id}: may_mean {m!r} is not a concept"


# (language, sentence, concept, negated, duration)
SPEC = [
    ("hi", "मेरी छाती में बहुत दर्द है", "chest_pain", False, None),
    ("hr", "म्हारी छाती में घणा दर्द सै", "chest_pain", False, None),
    ("pa", "ਮੇਰੀ ਛਾਤੀ ਵਿੱਚ ਬਹੁਤ ਦਰਦ ਹੈ", "chest_pain", False, None),
    ("hi", "बुखार नहीं है", "fever", True, None),
    ("pa", "ਮੈਨੂੰ ਬੁਖ਼ਾਰ ਨਹੀਂ ਹੈ", "fever", True, None),
    ("hi", "भूख नहीं लगती", "loss_of_appetite", False, None),
    ("pa", "ਭੁੱਖ ਨਹੀਂ ਲੱਗਦੀ", "loss_of_appetite", False, None),
    ("hi", "बस में चक्कर आता है", "dizziness", False, None),
    ("hi", "मुझे तीन दिन से बुखार है", "fever", False, "3 days"),
    ("pa", "ਮੈਨੂੰ ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਬੁਖ਼ਾਰ ਹੈ", "fever", False, "3 days"),
]


@pytest.mark.parametrize("lang,text,concept,negated,duration", SPEC)
def test_spec_sentences(lang: str, text: str, concept: str, negated: bool, duration: str | None) -> None:
    found = _found(text, lang)
    assert concept in found, f"{concept} not found in {text!r}: {list(found)}"
    assert found[concept].negated is negated
    if duration:
        assert extract_details(text, found[concept].span, lang).duration == duration


def test_haryanvi_chest_pain_highlight_covers_the_phrase() -> None:
    text = "म्हारी छाती में घणा दर्द सै"
    m = _found(text, "hr")["chest_pain"]
    assert m.patient_words == "छाती में घणा दर्द"
    assert text[m.span[0] : m.span[1]] == m.patient_words


def test_punjabi_weather_matches_nothing() -> None:
    assert match_phrases("ਅੱਜ ਮੌਸਮ ਬਹੁਤ ਵਧੀਆ ਹੈ", "pa") == []


def test_extra_word_does_not_break_the_match() -> None:
    assert "chest_pain" in _found("सीने में बहुत दर्द है", "hi")
    assert "chest_pain" in _found("सीने में दर्द है", "hi")


def test_negation_is_not_a_symptom_and_stays_local() -> None:
    found = _found("बुखार नहीं है लेकिन खांसी है", "hi")
    assert found["fever"].negated and not found["cough"].negated
    # the "नहीं" in "भूख नहीं लगती" belongs to that complaint, not to the fever next to it
    found = _found("भूख नहीं लगती और बुखार है", "hi")
    assert found["loss_of_appetite"].negated is False
    assert found["fever"].negated is False


def test_haryanvi_denial_uses_the_dialect_word() -> None:
    found = _found("खांसी कोनी सै", "hr")
    assert found["cough"].negated


def test_ambiguous_concept_carries_may_mean_for_the_doctor() -> None:
    m = _found("जी उचटता पड़ा है", "hr")["jee_uchatna"]
    assert m.ambiguous and m.may_mean == ("Loss of appetite", "Nausea", "Low mood")
    assert not _found("मुझे बुखार है", "hi")["fever"].ambiguous


def test_haryanvi_pack_is_not_used_for_hindi() -> None:
    assert "jee_uchatna" not in _found("जी उचटता पड़ा है", "hi")
    assert "jee_uchatna" in _found("जी उचटता पड़ा है", "hr")


def test_hindi_form_of_a_haryanvi_word_matches_in_hr() -> None:
    # Sarvam writes Haryanvi speech in Hindi; both spellings must work.
    assert "matha_bhannana" in _found("माथा भन्ना आता है", "hr")
    assert "matha_bhannana" in _found("माथा भन्ना आवे", "hr")


def test_short_words_must_match_exactly() -> None:
    # "दर्द" (4 code points) next to a near-miss must not match
    assert match_phrases("छाती में दरद", "hi") != []          # listed spelling
    assert match_phrases("छाती में दड़द", "hi") == []         # one letter off, under 5 code points


def test_long_words_tolerate_a_slip() -> None:
    assert "vomiting" in _found("मुझे उल्टिया हो रही हैं", "hi")   # dropped the anusvara


def test_non_overlapping_longest_match() -> None:
    sentence = "सीने में गैस का दर्द और साँस फूलना"
    matches = match_phrases(sentence, "hi")
    ids = [m.concept_id for m in matches]
    assert "chest_pain" in ids and "breathlessness" in ids
    assert matches[0].span[1] <= matches[1].span[0]


def test_nukta_and_chandrabindu_unification() -> None:
    assert normalise("आँखों में तेज़ दर्द").normalised == normalise("आंखों में तेज दर्द").normalised
    assert normalise("ਬੁਖ਼ਾਰ").normalised == normalise("ਬੁਖਾਰ").normalised


def test_tokens_keep_exact_spans_and_split_on_danda_and_hyphen() -> None:
    n = normalise("कभी-कभी दर्द।")
    assert n.tokens == ["कभी", "कभी", "दर्द"]
    assert "कभी-कभी दर्द" == n.original[n.token_orig_spans[0][0] : n.token_orig_spans[2][1]]


# ── intents ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text,finish", [
    ("बस", True), ("बस हो गया", True), ("बस, इतना ही", True), ("ਬੱਸ", True), ("ਬਸ ਹੋ ਗਿਆ", True),
    ("मुझे बस इतना ही कहना है, बस", True),
    ("बस में चक्कर आता है", False),
    ("मैं बस से आया हूँ", False),
    ("ਮੈਨੂੰ ਬੱਸ ਵਿੱਚ ਚੱਕਰ ਆਉਂਦੇ ਹਨ", False),
    ("मुझे बुखार हो गया है कल से", False),
    ("बसंत ऋतु है", False),
])
def test_finish_intent_is_whole_word_only(text: str, finish: bool) -> None:
    assert detect_intents(text).finish is finish


def test_bus_sentence_is_a_symptom_not_a_finish() -> None:
    assert detect_intents("बस में चक्कर आता है").finish is False
    assert "dizziness" in _found("बस में चक्कर आता है", "hi")


def test_medicine_and_repeat_intents() -> None:
    assert detect_intents("मैंने दवा खा ली है").medicine_request is False
    assert detect_intents("दवा बताइए").medicine_request is True
    assert detect_intents("ਦਵਾਈ ਦੱਸੋ").medicine_request is True
    assert detect_intents("फिर से बोलिए").repeat is True
    assert detect_intents("मेरा सिर दर्द है").medicine_request is False


# ── speed ─────────────────────────────────────────────────────────────────────

def test_one_utterance_matches_fast_with_1500_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    """A big pack must still answer in under 30 ms per utterance once the index is built."""
    import random

    from app.pipeline import lexicon

    rng = random.Random(7)
    letters = [chr(c) for c in range(0x0915, 0x0939)]
    words = ["".join(rng.choice(letters) for _ in range(rng.randint(4, 8))) for _ in range(6000)]
    pack = [
        {"concept": "fever", "slots": [rng.sample(words, 3), rng.sample(words, 3)], "window": 4,
         "negatable": True, "verified": False}
        for _ in range(1500)
    ]
    real = lexicon._read_pack
    monkeypatch.setattr(lexicon, "_read_pack", lambda name: pack if name == "hi" else real(name))
    lexicon._index.cache_clear()
    try:
        text = "मेरी छाती में बहुत दर्द है और तीन दिन से बुखार भी है"
        lexicon.match_phrases(text, "hi")           # builds the index
        t0 = time.perf_counter()
        for _ in range(20):
            lexicon.match_phrases(text, "hi")
        per_call_ms = (time.perf_counter() - t0) / 20 * 1000
    finally:
        lexicon._index.cache_clear()
    assert per_call_ms < 30, f"{per_call_ms:.1f} ms"


# ── Phase A: no false symptoms from everyday words ───────────────────────────

def test_candidate_files_are_never_loaded() -> None:
    from app.pipeline import lexicon

    read = []
    real = lexicon._read_pack
    lexicon._index.cache_clear()
    try:
        lexicon._read_pack = lambda name: (read.append(name), real(name))[1]  # type: ignore[assignment]
        for lang in ("hi", "hr", "pa", "mr"):
            lexicon._index(lang)
    finally:
        lexicon._read_pack = real  # type: ignore[assignment]
        lexicon._index.cache_clear()
    assert read and not [n for n in read if "candidates" in n]
    for lang in ("hi", "hr", "pa", "mr"):
        assert all(e.concept in load_concepts() for e in _index(lang).entries)
    # nothing in the loaded files is machine-mined
    for name in ("hi", "hr", "pa", "mr"):
        pack = json.loads((_REPO / "data" / "lexicon" / "packs" / f"{name}.json").read_text("utf-8"))
        assert all(e.get("source") == "manual" for e in pack), name


def test_every_loaded_concept_is_used_or_referenced() -> None:
    used = {e.concept for lang in ("hi", "hr", "pa", "mr") for e in _index(lang).entries}
    concepts = load_concepts()
    referenced = {m for c in concepts.values() if c.id in used for m in c.may_mean}
    assert set(concepts) <= used | referenced, set(concepts) - used - referenced
    junk = ("_change", "_discharge", "_swelling", "_bleeding", "_pressure", "_burning", "_itching", "_discomfort")
    assert not [c for c in concepts if c.endswith(junk) and c not in ("chest_burning", "stomach_burning", "ear_discharge")]


def _bad_pack(monkeypatch: pytest.MonkeyPatch, lang: str, item: dict) -> None:
    from app.pipeline import lexicon

    real = lexicon._read_pack
    name = lang if lang in ("pa", "mr") else "hi"
    monkeypatch.setattr(lexicon, "_read_pack", lambda n: [item] if n == name else real(n))
    lexicon._index.cache_clear()


@pytest.mark.parametrize("lang,word", [("pa", "ਗਈ"), ("hi", "गया"), ("hr", "मन्नै"), ("mr", "गेलो")])
def test_loader_refuses_a_stopword_as_a_single_word_symptom(monkeypatch: pytest.MonkeyPatch, lang: str, word: str) -> None:
    from app.pipeline.lexicon import LexiconError

    _bad_pack(monkeypatch, lang, {"concept": "fever", "slots": [[word]], "window": 1})
    try:
        with pytest.raises(LexiconError):
            _index(lang)
    finally:
        _index.cache_clear()


def test_loader_refuses_a_stopword_in_the_body_slot_but_allows_it_later(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.pipeline.lexicon import LexiconError

    _bad_pack(monkeypatch, "hi", {"concept": "chest_pain", "slots": [["बाहर"], ["दर्द"]], "window": 4})
    try:
        with pytest.raises(LexiconError):
            _index("hi")
        _bad_pack(monkeypatch, "hi", {"concept": "breathlessness", "slots": [["साँस"], ["चढ़"]], "window": 4})
        _index("hi")                                    # stopword "चढ़" in the second slot is fine
    finally:
        _index.cache_clear()


def test_loader_refuses_a_single_word_symptom_found_in_an_everyday_sentence(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.pipeline.lexicon import LexiconError

    _bad_pack(monkeypatch, "hi", {"concept": "fever", "slots": [["खेत"]], "window": 1})   # "हम खेत गए थे"
    try:
        with pytest.raises(LexiconError):
            _index("hi")
    finally:
        _index.cache_clear()


CONTEXT_SENTENCES = [
    ("pa", "ਮੈਂ ਸਵੇਰ ਤੋਂ ਬਿਮਾਰ ਹਾਂ ਅਤੇ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ", ["headache"]),
    ("pa", "ਮੇਰੀ ਮਾਂ ਹਸਪਤਾਲ ਗਈ ਸੀ", []),
    ("pa", "ਅਸੀਂ ਖੇਤ ਗਏ ਸੀ", []),
    ("pa", "ਮੈਂ ਬਾਹਰ ਗਿਆ ਸੀ", []),
    ("pa", "ਮੈਂ ਦਵਾਈ ਲੈ ਲਈ ਹੈ", []),
    ("pa", "ਹੋ ਰਹੇ ਹਨ", []),
    ("pa", "ਮੈਂ ਚੰਗੀ ਤਰ੍ਹਾਂ ਖਾ ਲਿਆ", []),
    ("pa", "ਹੱਡੀ ਵਿੱਚ ਦਰਦ ਹੈ", ["bone_pain"]),
    ("pa", "ਮੈਨੂੰ ਸਵੇਰ ਤੋਂ ਬੁਖ਼ਾਰ ਹੈ", ["fever"]),
    ("hi", "मुझे सुबह से बुखार है", ["fever"]),
    ("hi", "हाथ में दर्द है", ["limb_pain"]),
    ("hr", "मन्नै सुबह तै ताप सै", ["fever"]),
    ("hr", "रे भाई, तू कद आया", []),
    ("hr", "म्हारी माँ गई थी", []),
    ("hr", "मन्नै खेत म जाणा सै", []),
]


@pytest.mark.parametrize("lang,text,expected", CONTEXT_SENTENCES)
def test_context_sentences_give_no_wrong_symptom(lang: str, text: str, expected: list[str]) -> None:
    assert sorted(m.concept_id for m in match_phrases(text, lang)) == sorted(expected)


def test_haryanvi_highlight_is_the_symptom_word_not_mannai() -> None:
    (m,) = match_phrases("मन्नै सुबह तै ताप सै", "hr")
    assert m.patient_words == "ताप"


def test_generic_itch_word_is_only_itching() -> None:
    for lang, text in (("hi", "खुजली हो रही है"), ("pa", "ਖੁਜਲੀ ਹੋ ਰਹੀ ਹੈ")):
        assert [m.concept_id for m in match_phrases(text, lang)] == ["itching"]


def test_hand_and_bone_pain_are_not_body_aches_or_joint_pain() -> None:
    assert [m.concept_id for m in match_phrases("मेरे हाथ में दर्द है", "hi")] == ["limb_pain"]
    assert [m.concept_id for m in match_phrases("ਹੱਥ ਵਿੱਚ ਦਰਦ ਹੈ", "pa")] == ["limb_pain"]
    assert [m.concept_id for m in match_phrases("हड्डी में दर्द है", "hi")] == ["bone_pain"]
    assert [m.concept_id for m in match_phrases("गोडे में दर्द है", "hi")] == []   # knee spelling: Phase B
    assert "body_aches" in {m.concept_id for m in match_phrases("हाथ पैर टूट रहे हैं", "hi")}


# ── Phase B: matching quality ────────────────────────────────────────────────

@pytest.mark.parametrize("a,b", [
    ("घबरावै", "घबरावे"), ("दुखै", "दुखे"), ("टूटै", "टूटे"), ("आवै", "आवे"),      # ै = े
    ("कौन", "कोन"), ("चौक", "चोक"),                                                 # ौ = ो
    ("ਜਲਣ", "ਜਲਨ"), ("ਪਿਸ਼ਾਬ", "ਪਿਸ਼ਾਬ"), ("ਖਾਣਾ", "ਖਾਨਾ"),                           # ਣ = ਨ
    ("ਲ਼", "ਲ"),                                                           # ਲ਼ = ਲ
])
def test_spelling_variants_normalise_to_the_same_word(a: str, b: str) -> None:
    assert normalise(a).tokens == normalise(b).tokens


def test_spelling_variants_keep_nukta_and_chandrabindu_handling() -> None:
    assert normalise("आँख").tokens == normalise("आंख").tokens
    assert normalise("ज़ुकाम").tokens == normalise("जुकाम").tokens
    assert normalise("ਬੁਖ਼ਾਰ").tokens == normalise("ਬੁਖਾਰ").tokens


# (language, sentence, {concept: negated}, optional (duration, severity))
PHASE_B = [
    ("pa", "ਮੇਰੇ ਸਿਰ ਵਿੱਚ ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਬਹੁਤ ਦਰਦ ਹੈ", {"headache": False}, ("3 days", "severe")),
    ("pa", "ਪਿਸ਼ਾਬ ਕਰਦੇ ਸਮੇਂ ਜਲਣ ਹੁੰਦੀ ਹੈ", {"burning_urination": False}, None),
    ("hr", "जी घबरावै सै", {"jee_ghabrana": False}, None),
    ("hr", "गोड्डे दुखै सैं", {"joint_pain": False}, None),
    ("hr", "खांसी आवै सै अर बलगम भी आवै सै", {"cough": False, "phlegm": False}, None),
    ("hr", "कमर टूट री सै", {"back_pain": False}, None),
    ("hr", "म्हारे हाथ पैर टूटै सै", {"body_aches": False}, None),
    ("hi", "पेट में जलन नहीं है लेकिन सिर में दर्द है", {"headache": False, "stomach_burning": True}, None),
    ("pa", "ਪੇਟ ਵਿੱਚ ਜਲਣ ਨਹੀਂ ਹੈ ਪਰ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ", {"headache": False, "stomach_burning": True}, None),
    ("hi", "मेरे हाथ में दर्द है", {"limb_pain": False}, None),
]


@pytest.mark.parametrize("lang,text,expected,details", PHASE_B)
def test_phase_b_acceptance(lang: str, text: str, expected: dict, details) -> None:
    found = _found(text, lang)
    assert {c: m.negated for c, m in found.items()} == expected
    if details:
        (concept,) = expected
        d = extract_details(text, found[concept].span, lang)
        assert (d.duration, d.severity) == details


def test_modifier_words_do_not_count_toward_the_window() -> None:
    near = "सिर में दर्द है"
    far = "सिर में तीन दिन से बहुत दर्द है"
    assert "headache" in _found(near, "hi") and "headache" in _found(far, "hi")
    # but ordinary filler words still do
    assert "headache" not in _found("सिर के बारे में मुझे एक बात है कि दर्द", "hi")


def test_a_clause_breaker_blocks_a_match_from_spanning_it() -> None:
    assert "abdominal_pain" not in _found("पेट में जलन नहीं है लेकिन सिर में दर्द है", "hi")
    assert "abdominal_pain" not in _found("ਪੇਟ ਠੀਕ ਹੈ ਪਰ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ", "pa")
    assert "abdominal_pain" in _found("पेट में दर्द है", "hi")
    # a negation word beyond a clause breaker does not deny the symptom after it
    found = _found("बुखार है लेकिन खांसी नहीं है और सिर में दर्द है", "hi")
    assert found["fever"].negated is False and found["cough"].negated is True and found["headache"].negated is False


# HARYANVI_ONLY concepts come with the team's own Haryanvi phrases; every other concept must exist
# in Hindi, Haryanvi (which loads Hindi first) and Punjabi alike.
HARYANVI_ONLY = {"jee_uchatna", "matha_bhannana", "near_fainting"}


def test_hindi_haryanvi_and_punjabi_packs_cover_the_same_concepts() -> None:
    concepts = {lang: {e.concept for e in _index(lang).entries} for lang in ("hi", "hr", "pa", "mr")}
    assert concepts["hi"] == concepts["pa"], (concepts["hi"] ^ concepts["pa"])
    assert concepts["hi"] == concepts["mr"], (concepts["hi"] ^ concepts["mr"])
    assert concepts["hr"] - HARYANVI_ONLY == concepts["hi"], (concepts["hr"] - HARYANVI_ONLY) ^ concepts["hi"]
    assert HARYANVI_ONLY <= concepts["hr"]
    for want in ("phlegm", "sneezing", "blood_in_stool", "blurred_vision", "ear_discharge", "gas", "bloating", "acidity"):
        assert want in concepts["hi"]
    for lang in ("hi", "hr", "pa", "mr"):
        assert all(not e.verified for e in _index(lang).entries)


@pytest.mark.parametrize("text,finish", [
    ("बस इतना ही बताना है", True),
    ("बस इतना", True),
    ("ਬੱਸ ਇੰਨਾ ਹੀ ਦੱਸਣਾ ਹੈ", True),
    ("बस में चक्कर आता है", False),
    ("बस इतना ही चक्कर आता है", False),          # a symptom was said: not a goodbye
])
def test_longer_finish_phrases(text: str, finish: bool) -> None:
    from app.pipeline.run import detect_intents as di  # the same function run.py uses

    has_symptom = any(not m.negated for m in match_phrases(text, "pa" if "ਬ" in text else "hi"))
    assert di(text, has_symptom=has_symptom).finish is finish


# ── Marathi ───────────────────────────────────────────────────────────────────

MARATHI = [
    ("मला छातीत खूप दुखत आहे", {"chest_pain": False}, None),
    ("मला तीन दिवसांपासून डोके खूप दुखत आहे", {"headache": False}, ("3 days", "severe")),
    ("मला ताप नाही", {"fever": True}, None),
    ("भूक लागत नाही", {"loss_of_appetite": False}, None),
    ("लघवी करताना जळजळ होते", {"burning_urination": False}, None),
    ("पोटात जळजळ नाही पण डोके दुखत आहे", {"headache": False, "stomach_burning": True}, None),
    ("मला सकाळपासून ताप आहे", {"fever": False}, ("since this morning", None)),
    ("हातात दुखते", {"limb_pain": False}, None),
    ("हाडात दुखते", {"bone_pain": False}, None),
    ("ताप नाही पण खोकला आहे आणि कफ पडतो", {"fever": True, "cough": False, "phlegm": False}, None),
]


@pytest.mark.parametrize("text,expected,details", MARATHI)
def test_marathi_sentences(text: str, expected: dict, details) -> None:
    found = _found(text, "mr")
    assert {c: m.negated for c, m in found.items()} == expected
    if details:
        (concept,) = [c for c in expected if not expected[c]][:1] or list(expected)[:1]
        d = extract_details(text, found[concept].span, "mr")
        assert (d.duration, d.severity) == details


@pytest.mark.parametrize("text", [
    "मी सकाळपासून आजारी आहे", "माझी आई दवाखान्यात गेली होती", "आम्ही शेतात गेलो होतो", "मी बाहेर गेलो होतो",
    "मी औषध घेतले आहे", "होत आहेत", "मी चांगले जेवलो", "माझा मुलगा दहावीत शिकतो", "आम्ही बसने आलो आहोत",
])
def test_marathi_everyday_sentences_give_no_symptom(text: str) -> None:
    assert match_phrases(text, "mr") == []


def test_marathi_words_are_matched_exactly_not_fuzzily() -> None:
    # "शिकतो" (studies) is one letter from "शिंकतो" (sneezes): fuzzy matching would call it a symptom.
    assert match_phrases("माझा मुलगा शिकतो", "mr") == []
    assert [m.concept_id for m in match_phrases("मला शिंका येतात", "mr")] == ["sneezing"]
    assert _index("mr").entries and all(e.exact for e in _index("mr").entries)


def test_marathi_bus_is_not_a_goodbye_but_a_long_goodbye_is() -> None:
    from app.pipeline.intents import detect_intents

    assert detect_intents("बस मध्ये मला चक्कर येते", has_symptom=True).finish is False
    assert detect_intents("बस एवढंच सांगायचं आहे").finish is True
    assert detect_intents("औषध द्या").medicine_request is True
    assert detect_intents("पुन्हा सांगा").repeat is True


def test_marathi_postposition_attached_dates_and_devanagari_digits() -> None:
    assert extract_details("कालपासून ताप आहे", None, "mr").duration == "since yesterday"
    assert extract_details("३ दिवसांपासून ताप आहे", None, "mr").duration == "3 days"
    assert extract_details("दोन आठवड्यांपासून खोकला आहे", None, "mr").duration == "2 weeks"
