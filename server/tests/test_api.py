"""Full end-to-end API tests with no environment variables (Free mode)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.db import get_session
from app.main import app


@pytest.fixture()
def client() -> TestClient:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def _override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = _override_session
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_health_and_config_free_mode(client: TestClient) -> None:
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json() == {"ok": True}

    r_cfg = client.get("/api/config")
    assert r_cfg.status_code == 200
    cfg = r_cfg.json()
    assert cfg["mode"] == "free"
    assert cfg["tts"] == "browser"
    assert cfg["lexicon_size"] >= 12


def test_speech_endpoints_return_501_in_free_mode(client: TestClient) -> None:
    assert client.post("/api/stt").status_code == 501
    assert client.post("/api/tts").status_code == 501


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
    # 1) Normal green/amber patient arrives first
    s1 = client.post("/api/sessions", json={"name": "सुनीता", "age": 38, "sex": "F"}).json()
    assert s1["token_no"] == 1
    r1 = client.post(
        f"/api/sessions/{s1['id']}/utterances",
        json={"text": "दो हफ़्ते से बुखार है", "source": "browser"},
    )
    assert r1.status_code == 200
    assert r1.json()["triage"] == "green"

    # 2) Red-flag patient arrives second (chest pain + sweating)
    s2 = client.post("/api/sessions", json={"name": "रामेश", "age": 54, "sex": "M"}).json()
    assert s2["token_no"] == 2

    u1 = client.post(
        f"/api/sessions/{s2['id']}/utterances",
        json={"text": "आज सुबह से सीने में गैस का दर्द है", "source": "browser"},
    ).json()
    assert u1["triage"] == "amber"
    assert u1["follow_up"] is not None
    fid = u1["follow_up"]["id"]

    # Answer follow-up with sweating -> triggers red alert
    fu_res = client.post(
        f"/api/sessions/{s2['id']}/follow-ups/{fid}",
        json={"text": "हाँ, पसीना आता है"},
    ).json()
    assert fu_res["triage"] == "red"
    assert fu_res["alert"]["level"] == "red"

    # Medicine request gets gentle reply
    med_res = client.post(
        f"/api/sessions/{s2['id']}/utterances",
        json={"text": "किमें दवा बता दो", "source": "browser"},
    ).json()
    assert med_res["medicine_request"] is True
    assert "डॉक्टर साहब ही बताएंगे" in med_res["say_hi"]

    # Finish session
    fin = client.post(f"/api/sessions/{s2['id']}/finish").json()
    assert fin["token_no"] == s2["token_no"]

    # 3) Doctor queue puts red-flag patient (रामेश) at the top
    queue = client.get("/api/doctor/queue", headers=doc).json()
    assert len(queue) == 2
    assert queue[0]["id"] == s2["id"]
    assert queue[0]["triage"] == "red"

    # 4) Doctor history has alerts, findings with patient's words, medicine flag
    hist = client.get(f"/api/doctor/sessions/{s2['id']}", headers=doc).json()
    assert hist["asked_for_medicine"] is True
    assert len(hist["alerts"]) == 1
    assert any("सीने में गैस का दर्द" in f["patient_words"] for f in hist["findings"])

    # 5) Doctor edits finding and marks seen
    finding_id = hist["findings"][0]["id"]
    patched = client.patch(
        f"/api/doctor/findings/{finding_id}",
        json={"duration": "since 8 am"},
        headers=doc,
    ).json()
    assert patched["duration"] == "since 8 am"

    seen = client.post(f"/api/doctor/sessions/{s2['id']}/seen", headers=doc).json()
    assert seen == {"ok": True}

    queue_after = client.get("/api/doctor/queue", headers=doc).json()
    assert all(entry["id"] != s2["id"] for entry in queue_after)


def test_openapi_docs_lists_p0_endpoints(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    paths = set(schema["paths"].keys())
    expected = {
        "/api/health",
        "/api/config",
        "/api/sessions",
        "/api/sessions/{session_id}/utterances",
        "/api/sessions/{session_id}/follow-ups/{follow_up_id}",
        "/api/sessions/{session_id}/finish",
        "/api/doctor/queue",
        "/api/doctor/sessions/{session_id}",
        "/api/doctor/findings/{finding_id}",
        "/api/doctor/sessions/{session_id}/seen",
        "/api/stt",
        "/api/tts",
    }
    assert expected.issubset(paths)
