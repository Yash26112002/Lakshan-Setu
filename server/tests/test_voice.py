"""Sarvam-only voice: language mapping, parallel STT calls, translation limits, DB migration."""
from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

from app.db import _add_missing_columns, create_db_and_tables
from app.languages import reply_language, sarvam_code
from app.providers.translate import translate
from tests.test_api import _doctor_headers, client  # noqa: F401  (pytest fixture)


def test_language_mapping_matches_the_brief() -> None:
    assert [sarvam_code(x) for x in ("hi", "hr", "pa", "mr", "en")] == ["hi-IN", "hi-IN", "pa-IN", "mr-IN", "en-IN"]
    assert [reply_language(x) for x in ("hi", "hr", "pa", "mr")] == ["hi", "hi", "pa", "mr"]


@pytest.fixture()
def with_key(monkeypatch: pytest.MonkeyPatch):
    from app.config import get_settings

    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_config_reports_voice_with_a_key(client: TestClient, with_key) -> None:  # noqa: F811
    cfg = client.get("/api/config").json()
    assert cfg["voice"] is True and cfg["translate"] is True


@pytest.mark.parametrize(
    ("language", "code"), [("hi", "hi-IN"), ("hr", "hi-IN"), ("pa", "pa-IN"), ("mr", "mr-IN")]
)
def test_stt_maps_language_and_runs_both_calls_in_parallel(
    client: TestClient, with_key, monkeypatch: pytest.MonkeyPatch, language: str, code: str  # noqa: F811
) -> None:
    started: list[str] = []
    both_started = asyncio.Event()

    async def fake_transcribe(audio, filename, *, api_key, model, language_code):
        assert language_code == code
        started.append("transcribe")
        if len(started) == 2:
            both_started.set()
        await asyncio.wait_for(both_started.wait(), timeout=2)  # only returns if the other call started
        return "ਟੈਕਸਟ"

    async def fake_gist(audio, filename, *, api_key, model, language_code):
        assert language_code == code
        started.append("gist")
        if len(started) == 2:
            both_started.set()
        await asyncio.wait_for(both_started.wait(), timeout=2)
        return "text"

    monkeypatch.setattr("app.routers.speech.transcribe", fake_transcribe)
    monkeypatch.setattr("app.routers.speech.translate_to_english", fake_gist)
    r = client.post("/api/stt", files={"file": ("a.wav", b"RIFF", "audio/wav")}, data={"language": language}, headers=_doctor_headers(client))
    assert r.status_code == 200, r.text
    assert r.json() == {"text": "ਟੈਕਸਟ", "english_gist": "text"}


def test_stt_english_dictation_makes_one_call(
    client: TestClient, with_key, monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    async def fake_transcribe(audio, filename, *, api_key, model, language_code):
        assert language_code == "en-IN"
        return "paracetamol twice a day"

    async def boom(*a, **k):
        raise AssertionError("no gist call for English dictation")

    monkeypatch.setattr("app.routers.speech.transcribe", fake_transcribe)
    monkeypatch.setattr("app.routers.speech.translate_to_english", boom)
    r = client.post("/api/stt", files={"file": ("a.wav", b"RIFF", "audio/wav")}, data={"language": "en"}, headers=_doctor_headers(client))
    assert r.json()["text"] == "paracetamol twice a day"


def test_stt_rejects_unknown_language(client: TestClient, with_key) -> None:  # noqa: F811
    r = client.post("/api/stt", files={"file": ("a.wav", b"RIFF", "audio/wav")}, data={"language": "fr"}, headers=_doctor_headers(client))
    assert r.status_code == 422


def test_tts_maps_language(client: TestClient, with_key, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    seen: dict[str, str] = {}

    async def fake_tts(text, *, api_key, model, speaker, language_code):
        seen["code"] = language_code
        return b"RIFFwav"

    monkeypatch.setattr("app.routers.speech.text_to_speech", fake_tts)
    for lang, code in (("hi", "hi-IN"), ("hr", "hi-IN"), ("pa", "pa-IN"), ("mr", "mr-IN")):
        r = client.post("/api/tts", json={"text": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ", "lang": lang}, headers=_doctor_headers(client))
        assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
        assert seen["code"] == code
    assert client.post("/api/tts", json={"text": "x", "lang": "xx"}, headers=_doctor_headers(client)).status_code == 422


def test_translate_is_sarvam_only_and_en_paired() -> None:
    # No key: always None, never a network call.
    assert asyncio.run(translate("hello", "en-IN", "pa-IN")) is None
    assert asyncio.run(translate("hello", "en-IN", "hi-IN")) is None


def test_translate_refuses_non_english_pairs(with_key) -> None:
    assert asyncio.run(translate("नमस्ते", "hi-IN", "pa-IN")) is None
    assert asyncio.run(translate("hello", "en-IN", "ta-IN")) is None


def test_old_database_gets_the_new_columns() -> None:
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE sessions (id INTEGER PRIMARY KEY, token_no INTEGER NOT NULL, name TEXT, age INTEGER,"
                " sex TEXT, created_at DATETIME, status TEXT, triage TEXT, asked_for_medicine BOOLEAN,"
                " doctor_id INTEGER, submitted_at DATETIME, closed_at DATETIME)"
            )
        )
        conn.execute(text("INSERT INTO sessions (token_no, name, status, triage) VALUES (1, 'a', 'waiting', 'red')"))
        conn.execute(text("INSERT INTO sessions (token_no, name, status, triage) VALUES (2, 'b', 'follow_up', 'amber')"))
        conn.execute(
            text("CREATE TABLE doctor_questions (id INTEGER PRIMARY KEY, session_id INTEGER, text_hi TEXT, text_en TEXT)")
        )
    create_db_and_tables(engine)
    _add_missing_columns(engine)
    cols = {c["name"] for c in inspect(engine).get_columns("sessions")}
    assert "language" in cols
    assert "text_pa" in {c["name"] for c in inspect(engine).get_columns("doctor_questions")}
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT status, language FROM sessions ORDER BY id")).all()
    assert rows == [("waiting", "hi"), ("intake", "hi")]


def test_punjabi_intents_are_detected() -> None:
    from app.pipeline.intents import detect_intents

    assert detect_intents("ਬੱਸ").finish
    assert detect_intents("ਮੈਨੂੰ ਕੋਈ ਗੋਲੀ ਦੇ ਦਿਓ").medicine_request
    assert detect_intents("ਦੁਬਾਰਾ ਬੋਲੋ").repeat
    assert not detect_intents("ਮੇਰੇ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ").finish


async def test_text_to_speech_sends_exactly_these_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    """The exact JSON sent to Sarvam text-to-speech (field name: language_code)."""
    import base64

    from app.providers import sarvam

    sent: dict = {}

    class _Resp:
        def raise_for_status(self) -> None: ...
        def json(self) -> dict:
            return {"audios": [base64.b64encode(b"RIFFxxxx").decode()]}

    class _Client:
        async def post(self, url, headers=None, json=None, **kw):
            sent.update(url=url, headers=headers, json=json, extra=kw)
            return _Resp()

    monkeypatch.setattr(sarvam, "_client", _Client())
    audio = await sarvam.text_to_speech("ਸਤ ਸ੍ਰੀ ਅਕਾਲ", api_key="k", language_code="pa-IN")
    assert audio == b"RIFFxxxx"
    assert sent["url"] == "https://api.sarvam.ai/text-to-speech"
    assert sent["headers"]["api-subscription-key"] == "k"
    assert sent["json"] == {
        "text": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ",
        "language_code": "pa-IN",
        "model": "bulbul:v3",
        "speaker": "shubh",
        "output_audio_codec": "wav",
        "speech_sample_rate": 22050,
    }
    assert "target_language_code" not in sent["json"]
