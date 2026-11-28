"""The live consult loop: patient sends -> doctor asks -> patient answers -> prescription + PDF."""
from __future__ import annotations

from fastapi.testclient import TestClient

from tests.test_api import _doctor_headers, client  # noqa: F401  (pytest fixture)


def _new_patient(client: TestClient, name: str = "कमला", age: int = 58) -> int:
    r = client.post("/api/sessions", json={"name": name, "age": age, "sex": "F"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_patient_signup_requires_name_and_age(client: TestClient) -> None:
    assert client.post("/api/sessions", json={"name": "", "age": 30}).status_code == 422
    assert client.post("/api/sessions", json={"name": "राम"}).status_code == 422
    assert client.post("/api/sessions", json={"name": "राम", "age": 30}).status_code == 201


def test_doctor_signup_and_login(client: TestClient) -> None:
    r = client.post(
        "/api/auth/doctor/signup",
        json={"name": "Anil Kumar", "email": "anil@example.com", "password": "secret12", "clinic": "PHC Jind"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["doctor"]["name"] == "Dr. Anil Kumar"
    dup = client.post(
        "/api/auth/doctor/signup",
        json={"name": "Anil", "email": "anil@example.com", "password": "secret12"},
    )
    assert dup.status_code == 409
    bad = client.post("/api/auth/doctor/login", json={"email": "anil@example.com", "password": "wrong"})
    assert bad.status_code == 401
    ok = client.post("/api/auth/doctor/login", json={"email": "ANIL@example.com", "password": "secret12"})
    me = client.get("/api/auth/doctor/me", headers={"Authorization": f"Bearer {ok.json()['token']}"})
    assert me.json()["clinic"] == "PHC Jind"


def test_full_consult_loop(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _new_patient(client)

    client.post(f"/api/sessions/{sid}/utterances", json={"text": "दो दिन से ताप आवे से", "source": "typed"})
    state = client.get(f"/api/sessions/{sid}/state").json()
    assert state["status"] == "intake"

    client.post(f"/api/sessions/{sid}/finish")
    state = client.get(f"/api/sessions/{sid}/state").json()
    assert state["status"] == "waiting"
    assert state["queue_ahead"] == 0

    queue = client.get("/api/doctor/queue", headers=doc).json()
    assert queue[0]["id"] == sid and queue[0]["status"] == "waiting"

    # Doctor opens the visit -> patient sees the doctor's name
    client.post(f"/api/doctor/sessions/{sid}/open", headers=doc)
    state = client.get(f"/api/sessions/{sid}/state").json()
    assert state["status"] == "in_consult"
    assert state["doctor"]["name"] == "Dr. Meera Sharma"

    # Ready-made yes/no question appears on the patient's screen
    templates = client.get("/api/doctor/question-templates", headers=doc).json()
    assert any(t["id"] == "sweating" for t in templates)
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "vomiting"}, headers=doc)
    assert q.status_code == 201, q.text
    qid = q.json()["id"]
    # Only one open question at a time
    again = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "fever"}, headers=doc)
    assert again.status_code == 409

    state = client.get(f"/api/sessions/{sid}/state").json()
    assert state["question"]["text_hi"] == "क्या उल्टी हुई है?"
    assert [o["code"] for o in state["question"]["options"]] == ["yes", "no"]

    # Patient answers by voice in Haryanvi: "no"
    ans = client.post(f"/api/sessions/{sid}/questions/{qid}/answer", json={"text": "ना जी, उल्टी कोनी हुई"})
    assert ans.status_code == 200, ans.text
    assert ans.json()["question"] is None
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["questions"][0]["answer_code"] == "no"
    assert hist["questions"][0]["answer_en"] == "No"

    # Custom question in Hindi (works with no keys), spoken free answer
    q2 = client.post(
        f"/api/doctor/sessions/{sid}/questions",
        json={"text_hi": "खाना कितना खा रहे हो?", "kind": "free"},
        headers=doc,
    ).json()
    client.post(f"/api/sessions/{sid}/questions/{q2['id']}/answer", json={"text": "जी उचटता है, भूख नहीं लगती"})
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["questions"][1]["answer_text"].startswith("जी उचटता")
    assert "appetite" in (hist["questions"][1]["answer_en"] or "").lower() or hist["findings"]

    # English-only custom question needs a translation key -> clear 422 in free mode
    en_only = client.post(
        f"/api/doctor/sessions/{sid}/questions", json={"text_en": "Any cough?", "kind": "yes_no"}, headers=doc
    )
    assert en_only.status_code == 422

    # Prescription with live preview, then send
    item = {
        "medicine": "Paracetamol", "strength": "500 mg", "dose_count": "1", "form": "tablet",
        "frequency": "tds", "timing": "after_food", "duration_days": 3,
    }
    preview = client.post("/api/doctor/rx/preview", json={"items": [item]}, headers=doc).json()
    assert preview[0]["slots"] == {"morning": True, "afternoon": True, "night": True}
    assert "खाना खाने के बाद" in preview[0]["explain_hi"]

    assert client.get(f"/api/sessions/{sid}/prescription.pdf").status_code == 404
    sent = client.post(
        f"/api/sessions/{sid}/rx/approve",
        json={"items": [item], "advice_codes": ["fluids", "rest"], "follow_up_days": 5},
        headers=doc,
    )
    assert sent.status_code == 200, sent.text

    state = client.get(f"/api/sessions/{sid}/state").json()
    assert state["status"] == "done"
    rx = state["prescription"]
    assert rx["items"][0]["medicine"] == "Paracetamol"
    assert rx["advice"][0]["code"] == "fluids"
    assert rx["follow_up_hi"] == "5 दिन बाद फिर से दिखाइए।"

    pdf = client.get(f"/api/sessions/{sid}/prescription.pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:5] == b"%PDF-"

    # Closed visits leave the queue and show up under completed
    assert all(e["id"] != sid for e in client.get("/api/doctor/queue", headers=doc).json())
    assert any(e["id"] == sid for e in client.get("/api/doctor/completed", headers=doc).json())
    assert client.get("/api/doctor/stats", headers=doc).json()["done_today"] == 1


def test_yes_to_sweating_raises_red_flag(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _new_patient(client, "रमेश", 54)
    client.post(f"/api/sessions/{sid}/utterances", json={"text": "सीने में गैस का दर्द है", "source": "typed"})
    client.post(f"/api/sessions/{sid}/finish")
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "sweating"}, headers=doc).json()
    state = client.post(f"/api/sessions/{sid}/questions/{q['id']}/answer", json={"code": "yes"}).json()
    assert state["triage"] == "red"
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["alerts"] and hist["alerts"][0]["level"] == "red"
