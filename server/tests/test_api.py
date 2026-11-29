"""Full end-to-end API tests with no environment variables (typing-only mode)."""
from __future__ import annotations

import os
import re
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.db import get_session, normalise_url
from app.main import app


def _test_engine():
    """In-memory SQLite by default. Set TEST_DATABASE_URL (and DATABASE_URL to the same value) to run the
    suite on PostgreSQL instead: docker compose up -d db, then see docs/DECISIONS.md. The tables are
    dropped and recreated for every test, so use a throwaway database."""
    url = os.getenv("TEST_DATABASE_URL")
    if url:
        engine = create_engine(normalise_url(url), pool_pre_ping=True)
        SQLModel.metadata.drop_all(engine)
        return engine
    return create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)


class VisitAwareClient(TestClient):
    """A TestClient that behaves like the kiosk: it remembers the secret each new visit is given and sends it
    with every later call for that visit, and it fetches a signed link before downloading a prescription PDF.
    Pass your own `X-Visit-Token` header (even an empty one) to test what happens without it."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.visit_tokens: dict[int, str] = {}

    def request(self, method, url, **kwargs):  # type: ignore[override]
        path = str(url).split("?")[0]
        headers = dict(kwargs.get("headers") or {})
        match = re.match(r"^/api/sessions/(\d+)(/.*)?$", path)
        if match:
            sid = int(match.group(1))
            if method.upper() == "GET" and path.endswith("/prescription.pdf") and "sig=" not in str(url):
                link = self.request("POST", f"/api/sessions/{sid}/prescription-link", headers=kwargs.get("headers"))
                return link if link.status_code != 200 else self.request("GET", link.json()["url"])
            if "X-Visit-Token" not in headers and sid in self.visit_tokens:
                headers["X-Visit-Token"] = self.visit_tokens[sid]
        kwargs["headers"] = headers or None
        response = super().request(method, url, **kwargs)
        if method.upper() == "POST" and path == "/api/sessions" and response.status_code == 201:
            self.visit_tokens[response.json()["id"]] = response.json()["visit_token"]
        return response


@pytest.fixture()
def client() -> TestClient:
    engine = _test_engine()
    SQLModel.metadata.create_all(engine)

    def _override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = _override_session
    with VisitAwareClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_health_and_config_without_a_key(client: TestClient) -> None:
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json() == {"ok": True, "database": "ok"}

    cfg = client.get("/api/config").json()
    assert cfg["voice"] is False
    assert cfg["translate"] is False
    assert cfg["lexicon_size"] >= 12
    assert set(cfg) == {"voice", "translate", "lexicon_size", "email", "dev_email_log"}


def test_speech_endpoints_return_501_without_a_key(client: TestClient) -> None:
    doctor = _doctor_headers(client)
    for resp in (client.post("/api/stt", headers=doctor), client.post("/api/tts", headers=doctor)):
        assert resp.status_code == 501
        assert resp.json()["detail"] == "Voice needs a Sarvam key. You can type instead."


def _doctor_headers(client: TestClient) -> dict[str, str]:
    r = client.post(
        "/api/auth/doctor/login",
        json={"email": "demo@lakshansetu.in", "password": "demo1234"},
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_doctor_endpoints_need_sign_in(client: TestClient) -> None:
    assert client.get("/api/doctor/queue").status_code == 401


def test_full_patient_to_doctor_flow(client: TestClient) -> None:
    doc = _doctor_headers(client)
    s1 = client.post("/api/sessions", json={"name": "सुनीता", "age": 38, "sex": "F"}).json()
    assert s1["token_no"] == 1
    assert s1["language"] == "hi"
    r1 = client.post(
        f"/api/sessions/{s1['id']}/utterances",
        json={"text": "दो हफ़्ते से बुखार है", "source": "typed"},
    )
    assert r1.status_code == 200
    assert r1.json()["say"] == "ठीक है, और कुछ?"
    assert set(r1.json()) == {"matches", "medicine_request", "say", "finished"}
    assert r1.json()["finished"] is False

    s2 = client.post("/api/sessions", json={"name": "रामेश", "age": 54, "sex": "M"}).json()
    assert s2["token_no"] == 2
    u1 = client.post(
        f"/api/sessions/{s2['id']}/utterances",
        json={"text": "आज सुबह से सीने में गैस का दर्द है", "source": "typed"},
    ).json()
    # No automatic question, no alert: the patient only talks.
    assert u1["say"] == "ठीक है, और कुछ?"

    med_res = client.post(
        f"/api/sessions/{s2['id']}/utterances",
        json={"text": "किमें दवा बता दो", "source": "typed"},
    ).json()
    assert med_res["medicine_request"] is True
    assert "डॉक्टर साहब ही बताएंगे" in med_res["say"]

    fin = client.post(f"/api/sessions/{s2['id']}/finish").json()
    assert fin["token_no"] == s2["token_no"]
    assert "पहुँच गई" in fin["say"]
    client.post(f"/api/sessions/{s1['id']}/finish")

    # First come, first served: s2 was sent first, so it comes first.
    queue = client.get("/api/doctor/queue", headers=doc).json()
    assert [e["id"] for e in queue] == [s2["id"], s1["id"]]
    assert set(queue[0]) == {
        "id", "token_no", "name", "age", "sex", "language", "status", "chief_complaint_en", "symptoms_en",
        "waiting_min", "submitted_at", "created_at", "doctor_name", "awaiting_answer", "closed_at",
    }
    assert queue[0]["language"] == "hi"

    hist = client.get(f"/api/doctor/sessions/{s2['id']}", headers=doc).json()
    assert hist["asked_for_medicine"] is True
    assert set(hist) == {
        "session", "chief_complaint_en", "findings", "asked_for_medicine", "transcript", "questions", "prescription",
    }
    assert set(hist["session"]) >= {"id", "token_no", "name", "age", "sex", "language"}
    assert any("सीने में गैस" in f["patient_words"] for f in hist["findings"])

    finding_id = hist["findings"][0]["id"]
    patched = client.patch(
        f"/api/doctor/findings/{finding_id}",
        json={"duration": "since 8 am"},
        headers=doc,
    ).json()
    assert patched["duration"] == "since 8 am"

    # A visit closes only with a prescription: there is no "close without one" endpoint.
    assert client.post(f"/api/doctor/sessions/{s2['id']}/seen", headers=doc).status_code in (404, 405)
    queue_after = client.get("/api/doctor/queue", headers=doc).json()
    assert any(entry["id"] == s2["id"] for entry in queue_after)

    # Transcript times are full UTC timestamps, so each screen shows its own local time.
    at = datetime.fromisoformat(hist["transcript"][0]["at"].replace("Z", "+00:00"))
    assert at.utcoffset() == timedelta(0)
    assert abs(datetime.now(timezone.utc) - at) < timedelta(minutes=5)


def test_patient_state_shape(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"name": "राम", "age": 30}).json()["id"]
    state = client.get(f"/api/sessions/{sid}/state").json()
    assert set(state) == {
        "id", "token_no", "name", "age", "sex", "language", "status", "queue_ahead",
        "doctor", "question", "prescription", "symptoms",
    }
    assert state["language"] == "hi"


def test_openapi_docs_lists_endpoints(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    paths = set(schema["paths"].keys())
    expected = {
        "/api/health",
        "/api/config",
        "/api/sessions",
        "/api/sessions/{session_id}/utterances",
        "/api/sessions/{session_id}/finish",
        "/api/doctor/queue",
        "/api/doctor/sessions/{session_id}",
        "/api/doctor/findings/{finding_id}",
        "/api/stt",
        "/api/tts",
    }
    assert expected.issubset(paths)
    assert "/api/doctor/sessions/{session_id}/seen" not in paths
    # The prescription is filled in by hand: no endpoint turns a dictation into medicine rows.
    assert "post" not in schema["paths"].get("/api/sessions/{session_id}/rx", {})
    assert not any("follow-ups" in p for p in paths)


def test_denied_symptom_is_shown_apart_and_a_bus_does_not_finish_the_visit(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = client.post("/api/sessions", json={"name": "ਗੁਰਪ੍ਰੀਤ", "age": 40, "language": "pa"}).json()["id"]

    first = client.post(
        f"/api/sessions/{sid}/utterances", json={"text": "ਮੈਨੂੰ ਬੁਖ਼ਾਰ ਨਹੀਂ ਹੈ, ਪਰ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ", "source": "typed"}
    ).json()
    assert {(m["label_en"], m["negated"]) for m in first["matches"]} == {("Fever", True), ("Headache", False)}

    bus = client.post(
        f"/api/sessions/{sid}/utterances", json={"text": "ਮੈਨੂੰ ਬੱਸ ਵਿੱਚ ਚੱਕਰ ਆਉਂਦੇ ਹਨ", "source": "typed"}
    ).json()
    assert bus["finished"] is False
    assert [m["label_en"] for m in bus["matches"]] == ["Dizziness (chakkar)"]
    assert client.post(f"/api/sessions/{sid}/utterances", json={"text": "ਬੱਸ", "source": "typed"}).json()["finished"] is True

    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    by_label = {f["label_en"]: f for f in hist["findings"]}
    assert by_label["Fever"]["negated"] is True
    assert by_label["Headache"]["negated"] is False
    assert by_label["Dizziness (chakkar)"]["may_mean"] == ["Vertigo", "Near-fainting (blackouts)"]
    # "no fever" is not a symptom: it is not the complaint and not in the queue's symptom list
    assert "Fever" not in hist["chief_complaint_en"]
    queue = client.get("/api/doctor/queue", headers=doc).json()
    assert "Fever" not in queue[0]["symptoms_en"]
    assert set(queue[0]["symptoms_en"]) == {"Headache", "Dizziness (chakkar)"}


def test_chief_complaint_is_the_first_thing_said_not_a_word_like_morning(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = client.post("/api/sessions", json={"name": "ਗੁਰਪ੍ਰੀਤ", "age": 40, "language": "pa"}).json()["id"]
    turn = client.post(
        f"/api/sessions/{sid}/utterances",
        json={"text": "ਮੈਂ ਸਵੇਰ ਤੋਂ ਬਿਮਾਰ ਹਾਂ ਅਤੇ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ", "source": "typed"},
    ).json()
    assert [m["label_en"] for m in turn["matches"]] == ["Headache"]
    client.post(f"/api/sessions/{sid}/finish")
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["chief_complaint_en"] == "Headache, since this morning"
    assert [f["label_en"] for f in hist["findings"]] == ["Headache"]


def test_chief_complaint_follows_the_order_spoken_across_utterances(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = client.post("/api/sessions", json={"name": "राम", "age": 40}).json()["id"]
    for text in ("मुझे बुखार नहीं है", "पेट में दर्द है", "सिर में भी दर्द है"):
        client.post(f"/api/sessions/{sid}/utterances", json={"text": text, "source": "typed"})
    client.post(f"/api/sessions/{sid}/finish")
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["chief_complaint_en"] == "Abdominal pain"        # the denied fever is skipped


def test_a_longer_goodbye_finishes_the_visit_but_a_bus_does_not(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"name": "राम", "age": 40}).json()["id"]
    bus = client.post(f"/api/sessions/{sid}/utterances", json={"text": "बस में चक्कर आता है", "source": "typed"}).json()
    assert bus["finished"] is False
    done = client.post(f"/api/sessions/{sid}/utterances", json={"text": "बस इतना ही बताना है", "source": "typed"}).json()
    assert done["finished"] is True
    assert client.get(f"/api/sessions/{sid}/state").json()["status"] == "waiting"


def test_health_reports_a_database_that_does_not_answer(client: TestClient) -> None:
    class BrokenSession:
        def execute(self, *_a, **_k):
            raise RuntimeError("connection to server at secret-host.example.com failed (password=hunter2)")

        def close(self) -> None:
            pass

    app.dependency_overrides[get_session] = lambda: iter([BrokenSession()])
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"ok": False, "database": "error"}  # no host, no message, nothing to leak
    assert "secret-host" not in r.text and "hunter2" not in r.text


def test_pages_are_revalidated_but_real_files_are_not_forced(client: TestClient) -> None:
    from app.main import _DIST

    if not (_DIST / "index.html").exists():
        pytest.skip("web/dist is not built")
    home = client.get("/")
    missing = client.get("/founders/not-added-yet.jpg")  # not a file: the site answers with the app page
    assert home.headers["content-type"].startswith("text/html") and home.headers["cache-control"] == "no-cache"
    assert missing.headers["content-type"].startswith("text/html") and missing.headers["cache-control"] == "no-cache"
    asset = next((_DIST / "assets").glob("*.css"))
    assert "cache-control" not in client.get(f"/assets/{asset.name}").headers  # a real file is left alone
