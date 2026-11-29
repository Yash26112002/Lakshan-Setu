"""The live consult loop: patient sends -> doctor asks -> patient answers -> prescription + PDF."""
from __future__ import annotations

import pytest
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


def test_doctor_signup_and_login(client: TestClient, sent_emails) -> None:
    from tests.test_email_signup import START, signup_with_code

    out = signup_with_code(client, sent_emails, "anil@example.com")
    assert out["doctor"]["name"] == "Dr. Anil Kumar"
    # The same email cannot be used again: the start call looks normal but no code is sent for it.
    n = len(sent_emails)
    dup = client.post(START, json={"name": "Anil", "email": "anil@example.com", "password": "secret-pass-1"})
    assert dup.status_code == 202 and sent_emails[n].existing_account
    bad = client.post("/api/auth/doctor/login", json={"email": "anil@example.com", "password": "wrong"})
    assert bad.status_code == 401
    ok = client.post("/api/auth/doctor/login", json={"email": "ANIL@example.com", "password": "secret-pass-1"})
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

    # Custom question in Hindi (works with no keys): always answered by speaking or typing
    q2 = client.post(
        f"/api/doctor/sessions/{sid}/questions",
        json={"text_hi": "खाना कितना खा रहे हो?"},
        headers=doc,
    ).json()
    assert (q2["kind"], q2["options"]) == ("free", [])
    client.post(f"/api/sessions/{sid}/questions/{q2['id']}/answer", json={"text": "जी उचटता है, भूख नहीं लगती"})
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["questions"][1]["answer_text"].startswith("जी उचटता")
    assert hist["questions"][1]["answer_text"]

    # English-only custom question needs a Sarvam key -> clear 422 without one
    en_only = client.post(
        f"/api/doctor/sessions/{sid}/questions", json={"text_en": "Any cough?"}, headers=doc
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


def test_yes_answer_is_only_recorded(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _new_patient(client, "रमेश", 54)
    client.post(f"/api/sessions/{sid}/utterances", json={"text": "सीने में गैस का दर्द है", "source": "typed"})
    client.post(f"/api/sessions/{sid}/finish")
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "sweating"}, headers=doc).json()
    state = client.post(f"/api/sessions/{sid}/questions/{q['id']}/answer", json={"code": "yes"}).json()
    assert state["status"] == "in_consult"
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["questions"][0]["answer_code"] == "yes"


def test_custom_question_ignores_an_old_yes_no_kind(client: TestClient) -> None:
    """There is no Yes/No toggle for the doctor's own questions any more: a stale screen sending one gets a spoken question."""
    doc = _doctor_headers(client)
    sid = _new_patient(client)
    client.post(f"/api/sessions/{sid}/finish")
    q = client.post(
        f"/api/doctor/sessions/{sid}/questions", json={"text_hi": "खांसी है?", "kind": "yes_no"}, headers=doc
    ).json()
    assert (q["kind"], q["options"]) == ("free", [])


def test_spoken_answer_gets_an_english_gist_in_the_transcript(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Answers to the doctor's questions read in English in the full transcript, like the first lines."""
    from app.routers import sessions as sessions_router

    async def fake_translate(text: str, source: str, target: str) -> str:
        return {"मुझे बुखार है": "I have fever", "हाँ जी, रात को पसीना आता है": "Yes, I sweat at night"}[text]

    monkeypatch.setattr(sessions_router, "translate", fake_translate)
    doc = _doctor_headers(client)
    sid = _new_patient(client, "रमेश", 54)
    client.post(f"/api/sessions/{sid}/utterances", json={"text": "मुझे बुखार है", "source": "typed"})
    client.post(f"/api/sessions/{sid}/finish")
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "sweating"}, headers=doc).json()
    client.post(f"/api/sessions/{sid}/questions/{q['id']}/answer", json={"text": "हाँ जी, रात को पसीना आता है"})

    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert [t["english_gist"] for t in hist["transcript"]] == ["I have fever", "Yes, I sweat at night"]
    assert hist["questions"][0]["answer_en"] == "Yes, I sweat at night"


def test_tapped_answer_is_kept_in_the_patients_language(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = client.post("/api/sessions", json={"name": "ਗੁਰਪ੍ਰੀਤ", "age": 45, "language": "pa"}).json()["id"]
    client.post(f"/api/sessions/{sid}/finish")
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "fever"}, headers=doc).json()
    client.post(f"/api/sessions/{sid}/questions/{q['id']}/answer", json={"code": "no"})
    answered = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()["questions"][0]
    assert (answered["answer_code"], answered["answer_text"], answered["answer_en"]) == ("no", "ਨਹੀਂ", "No")


def test_session_language_is_stored_and_validated(client: TestClient) -> None:
    doc = _doctor_headers(client)
    bad = client.post("/api/sessions", json={"name": "राम", "age": 30, "language": "fr"})
    assert bad.status_code == 422
    for lang in ("hi", "hr", "pa", "mr"):
        r = client.post("/api/sessions", json={"name": "राम", "age": 30, "language": lang})
        assert r.status_code == 201
        assert r.json()["language"] == lang
        sid = r.json()["id"]
        assert client.get(f"/api/sessions/{sid}/state").json()["language"] == lang
        client.post(f"/api/sessions/{sid}/finish")
    queue = client.get("/api/doctor/queue", headers=doc).json()
    assert sorted(e["language"] for e in queue) == ["hi", "hr", "mr", "pa"]


def test_punjabi_patient_gets_punjabi_replies_and_question_text(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = client.post("/api/sessions", json={"name": "ਗੁਰਪ੍ਰੀਤ", "age": 45, "language": "pa"}).json()["id"]
    turn = client.post(f"/api/sessions/{sid}/utterances", json={"text": "ਮੇਰੇ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ", "source": "typed"}).json()
    assert turn["say"] == "ਠੀਕ ਹੈ, ਹੋਰ ਕੁਝ?"
    fin = client.post(f"/api/sessions/{sid}/finish").json()
    assert "ਡਾਕਟਰ" in fin["say"]

    # A ready-made question carries its own Punjabi text, so it needs no key.
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "fever"}, headers=doc)
    assert q.status_code == 201
    assert q.json()["text_pa"] == "ਕੀ ਤੁਹਾਨੂੰ ਬੁਖ਼ਾਰ ਹੈ?"
    assert [o["label_pa"] for o in q.json()["options"]] == ["ਹਾਂ", "ਨਹੀਂ"]
    state = client.get(f"/api/sessions/{sid}/state").json()
    assert state["question"]["text_hi"] == "क्या आपको बुखार है?"


def test_haryanvi_patient_gets_hindi_replies(client: TestClient) -> None:
    sid = client.post("/api/sessions", json={"name": "राम", "age": 30, "language": "hr"}).json()["id"]
    turn = client.post(f"/api/sessions/{sid}/utterances", json={"text": "माथा भन्नावे से", "source": "typed"}).json()
    assert turn["say"] == "ठीक है, और कुछ?"


# ── Phase 3: Punjabi end to end ───────────────────────────────────────────────

def _punjabi_visit_with_rx(client: TestClient, doc: dict) -> int:
    sid = client.post("/api/sessions", json={"name": "ਗੁਰਪ੍ਰੀਤ ਸਿੰਘ", "age": 52, "sex": "M", "language": "pa"}).json()["id"]
    client.post(f"/api/sessions/{sid}/utterances", json={"text": "ਮੈਨੂੰ ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਬਹੁਤ ਬੁਖ਼ਾਰ ਹੈ", "source": "typed"})
    client.post(f"/api/sessions/{sid}/finish")
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "since_when"}, headers=doc).json()
    assert q["options"][1]["label_pa"] == "2-3 ਦਿਨਾਂ ਤੋਂ"
    # The patient answers a choice question in Punjabi.
    client.post(f"/api/sessions/{sid}/questions/{q['id']}/answer", json={"text": "ਇੱਕ ਹਫ਼ਤੇ ਤੋਂ"})
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["questions"][0]["answer_code"] == "one_week"

    item = {"medicine": "Paracetamol", "strength": "500 mg", "dose_count": "1", "form": "tablet",
            "frequency": "tds", "timing": "after_food", "duration_days": 3}
    preview = client.post("/api/doctor/rx/preview", json={"items": [item]}, headers=doc).json()
    assert preview[0]["explain_pa"] == "Paracetamol 500 mg ਦੀ ਇੱਕ ਗੋਲੀ, ਦਿਨ ਵਿੱਚ ਤਿੰਨ ਵਾਰ, ਖਾਣਾ ਖਾਣ ਤੋਂ ਬਾਅਦ, 3 ਦਿਨ ਤੱਕ।"
    assert preview[0]["explain_hi"].startswith("Paracetamol 500 mg की एक गोली")
    sent = client.post(
        f"/api/sessions/{sid}/rx/approve",
        json={"items": [item], "advice_codes": ["fluids", "rest"], "follow_up_days": 5}, headers=doc,
    )
    assert sent.status_code == 200, sent.text
    return sid


def test_punjabi_prescription_in_state(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _punjabi_visit_with_rx(client, doc)
    rx = client.get(f"/api/sessions/{sid}/state").json()["prescription"]
    assert rx["items"][0]["timing_pa"] == "ਖਾਣਾ ਖਾਣ ਤੋਂ ਬਾਅਦ"
    assert rx["items"][0]["duration_pa"] == "3 ਦਿਨ"
    assert [a["pa"] for a in rx["advice"]] == ["ਪਾਣੀ ਅਤੇ ਤਰਲ ਚੀਜ਼ਾਂ ਵੱਧ ਪੀਓ।", "ਆਰਾਮ ਕਰੋ।"]
    assert rx["follow_up_pa"] == "5 ਦਿਨ ਬਾਅਦ ਦੁਬਾਰਾ ਦਿਖਾਓ।"
    assert rx["follow_up_hi"] == "5 दिन बाद फिर से दिखाइए।"      # Hindi is unchanged
    assert rx["explanation_pa"].startswith("Paracetamol 500 mg ਦੀ ਇੱਕ ਗੋਲੀ")


def _pdf_text_and_fonts(pdf_bytes: bytes) -> tuple[str, set[str]]:
    import fitz  # PyMuPDF (test-only)

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    return "".join(p.get_text() for p in doc), {f[3] for p in doc for f in p.get_fonts()}


def test_punjabi_pdf_uses_gurmukhi_font(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _punjabi_visit_with_rx(client, doc)
    pdf = client.get(f"/api/sessions/{sid}/prescription.pdf")
    assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
    text, fonts = _pdf_text_and_fonts(pdf.content)
    assert any("Gurmukhi" in f for f in fonts), fonts
    assert not any("Tiro" in f or "Mukta" in f for f in fonts)
    # ASCII parts survive extraction (Gurmukhi extraction is unreliable for shaped text)
    assert "Paracetamol 500 mg" in text and "Review after 5 days" in text


def test_hindi_pdf_is_unchanged_by_the_punjabi_work(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _new_patient(client)
    item = {"medicine": "Paracetamol", "strength": "500 mg", "dose_count": "1", "form": "tablet",
            "frequency": "bd", "timing": "after_food", "duration_days": 3}
    client.post(f"/api/sessions/{sid}/rx/approve", json={"items": [item], "advice_codes": ["rest"]}, headers=doc)
    text, fonts = _pdf_text_and_fonts(client.get(f"/api/sessions/{sid}/prescription.pdf").content)
    assert any("Mukta" in f for f in fonts) and not any("Gurmukhi" in f for f in fonts)
    assert "Paracetamol 500 mg" in text


def test_custom_advice_for_a_punjabi_patient_falls_back_to_english_on_the_pdf(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = client.post("/api/sessions", json={"name": "ਗੁਰਪ੍ਰੀਤ", "age": 40, "language": "pa"}).json()["id"]
    sent = client.post(
        f"/api/sessions/{sid}/rx/approve", json={"items": [], "custom_advice_en": "Walk for 20 minutes"}, headers=doc
    )
    assert sent.status_code == 200
    text, _ = _pdf_text_and_fonts(client.get(f"/api/sessions/{sid}/prescription.pdf").content)
    assert "Walk for 20 minutes" in text      # no key -> no Punjabi, so English instead of Devanagari boxes


def test_long_advice_wraps_in_its_own_column_on_the_pdf(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """A doctor's own advice can be long. The patient's language wraps in the left column (20-105 mm) and the English
    in the right one (108-195 mm). They used to be single lines, so a long one ran into the other."""
    import fitz  # PyMuPDF (test-only)

    import app.providers.translate as tr

    advice_en = "Take rest and avoid heavy lifting because it can cause you to vomit in the future"
    advice_hi = "आराम करें और भारी उठाने से बचें क्योंकि इससे भविष्य में आपको उल्टी हो सकती है।"

    async def fake_translate(text: str, source: str, target: str) -> str | None:
        return advice_hi if (text, target) == (advice_en, "hi-IN") else None

    monkeypatch.setattr(tr, "translate", fake_translate)
    doc = _doctor_headers(client)
    sid = _new_patient(client)
    sent = client.post(
        f"/api/sessions/{sid}/rx/approve", json={"items": [], "advice_codes": ["rest"], "custom_advice_en": advice_en},
        headers=doc,
    )
    assert sent.status_code == 200, sent.text
    page = fitz.open(stream=client.get(f"/api/sessions/{sid}/prescription.pdf").content, filetype="pdf")[0]
    mm = 72 / 25.4
    below = page.search_for("Advice")[0].y1
    spans = [
        s for b in page.get_text("dict")["blocks"] for line in b.get("lines", []) for s in line["spans"]
        if s["bbox"][1] > below and s["text"].strip()
    ]
    devanagari = [s for s in spans if any("ऀ" <= ch <= "ॿ" for ch in s["text"])]
    english = [s for s in spans if s["text"].strip().split()[0] in advice_en.split()]
    assert len(devanagari) >= 2 and len(english) >= 2      # both texts wrapped onto a second line
    assert all(s["bbox"][2] <= 105.5 * mm for s in devanagari)
    assert all(107.5 * mm <= s["bbox"][0] and s["bbox"][2] <= 195.5 * mm for s in english)


def test_every_template_has_punjabi_text() -> None:
    import json

    from app.paths import DATA_DIR

    for q in json.loads((DATA_DIR / "consult" / "questions.json").read_text("utf-8")):
        assert q["pa"] and q["verified"] is False
        for o in q.get("options", []):
            assert o["label_pa"]
    for a in json.loads((DATA_DIR / "consult" / "advice.json").read_text("utf-8")):
        assert a["pa"] and a["verified"] is False
    rx = json.loads((DATA_DIR / "rx" / "rx_templates.json").read_text("utf-8"))
    for section, hi_vals in rx["hi"].items():
        if isinstance(hi_vals, dict):
            assert set(rx["pa"][section]) == set(hi_vals), section
        else:
            assert rx["pa"][section]


def test_punjabi_yes_no_answers(client: TestClient) -> None:
    from app.pipeline.consult import resolve_answer

    assert resolve_answer("yes_no", [], "ਨਹੀਂ ਜੀ, ਬੁਖ਼ਾਰ ਨਹੀਂ ਹੈ") == "no"
    assert resolve_answer("yes_no", [], "ਹਾਂ ਜੀ") == "yes"


def test_gurmukhi_font_covers_every_punjabi_string_the_slip_can_print() -> None:
    """The PDF draws these with Noto Sans Gurmukhi; a character it lacks would print as an empty box."""
    import json

    from fontTools.ttLib import TTFont

    from app.paths import ASSETS_DIR, DATA_DIR
    from app.pdf import _TEXT

    def strings(node):
        if isinstance(node, str):
            yield node
        elif isinstance(node, dict):
            for v in node.values():
                yield from strings(v)
        elif isinstance(node, list):
            for v in node:
                yield from strings(v)

    rx = json.loads((DATA_DIR / "rx" / "rx_templates.json").read_text("utf-8"))["pa"]
    advice = [a["pa"] for a in json.loads((DATA_DIR / "consult" / "advice.json").read_text("utf-8"))]
    cmap = TTFont(ASSETS_DIR / "fonts" / "NotoSansGurmukhi_400Regular.ttf").getBestCmap()
    from app.pipeline.normalise import clean_token  # noqa: F401  (keeps nukta: the PDF prints it)

    chars = {c for t in [*strings(rx), *advice, *strings(_TEXT["pa"])] for c in t if not c.isspace()}
    assert not {c for c in chars if ord(c) not in cmap}


def test_any_dose_pattern_the_doctor_picks(client: TestClient) -> None:
    """The doctor taps morning / afternoon / night; "0-1-1" was not one of the old fixed buttons."""
    doc = _doctor_headers(client)
    item = {"medicine": "Cetirizine", "strength": "10 mg", "dose_count": "1", "form": "tablet",
            "frequency": "0-1-1", "timing": "after_food", "duration_days": 5}
    line = client.post("/api/doctor/rx/preview", json={"items": [item]}, headers=doc).json()[0]
    assert line["slots"] == {"morning": False, "afternoon": True, "night": True}
    assert line["explain_hi"] == "Cetirizine 10 mg की एक गोली, दिन में दो बार, दोपहर और रात को, खाना खाने के बाद, 5 दिन तक।"
    assert "ਦਿਨ ਵਿੱਚ ਦੋ ਵਾਰ, ਦੁਪਹਿਰ ਅਤੇ ਰਾਤ ਨੂੰ" in line["explain_pa"]

    sid = _new_patient(client)
    client.post(f"/api/sessions/{sid}/finish")
    sent = client.post(f"/api/sessions/{sid}/rx/approve", json={"items": [item], "advice_codes": []}, headers=doc)
    assert sent.status_code == 200, sent.text
    rx = client.get(f"/api/sessions/{sid}/state").json()["prescription"]
    assert rx["items"][0]["frequency"] == "0-1-1"
    assert rx["items"][0]["slots"] == {"morning": False, "afternoon": True, "night": True}
    assert client.get(f"/api/sessions/{sid}/prescription.pdf").status_code == 200


def test_dose_pattern_wording_for_every_combination() -> None:
    from itertools import product

    from app.pipeline.rx_explain import dose_slots, frequency_text

    for bits in product("01", repeat=3):
        pattern = "-".join(bits)
        slots = dose_slots(pattern)
        assert [slots["morning"], slots["afternoon"], slots["night"]] == [b == "1" for b in bits]
        for lang in ("hi", "pa", "mr"):
            assert bool(frequency_text(pattern, lang)) == ("1" in bits), (pattern, lang)
    assert frequency_text("1-0-0", "hi") == "दिन में एक बार, सुबह"
    assert frequency_text("1-1-1", "hi") == "दिन में तीन बार, सुबह, दोपहर और रात को"
    # Codes saved by older builds still read the same.
    assert frequency_text("tds", "hi") == "दिन में तीन बार"
    assert dose_slots("bd") == {"morning": True, "afternoon": False, "night": True}


# ── Marathi end to end ────────────────────────────────────────────────────────

def _marathi_visit_with_rx(client: TestClient, doc: dict) -> int:
    sid = client.post("/api/sessions", json={"name": "सुनील पाटील", "age": 52, "sex": "M", "language": "mr"}).json()["id"]
    turn = client.post(f"/api/sessions/{sid}/utterances", json={"text": "मला तीन दिवसांपासून डोके खूप दुखत आहे", "source": "typed"}).json()
    assert turn["say"] == "ठीक आहे, आणखी काही?"
    assert [m["label_en"] for m in turn["matches"]] == ["Headache"]
    fin = client.post(f"/api/sessions/{sid}/finish").json()
    assert "डॉक्टरांपर्यंत" in fin["say"]
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "since_when"}, headers=doc).json()
    assert q["text_mr"] == "ही तक्रार कधीपासून आहे?"
    assert q["options"][1]["label_mr"] == "२-३ दिवसांपासून"
    state = client.get(f"/api/sessions/{sid}/state").json()
    assert state["question"]["text_mr"] == q["text_mr"] and state["language"] == "mr"
    client.post(f"/api/sessions/{sid}/questions/{q['id']}/answer", json={"text": "एका आठवड्यापासून"})
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["questions"][0]["answer_code"] == "one_week"

    item = {"medicine": "Paracetamol", "strength": "500 mg", "dose_count": "1", "form": "tablet",
            "frequency": "1-1-1", "timing": "after_food", "duration_days": 3}
    preview = client.post("/api/doctor/rx/preview", json={"items": [item]}, headers=doc).json()
    assert preview[0]["explain_mr"] == "Paracetamol 500 mg ची एक गोळी, दिवसातून तीनदा, सकाळी, दुपारी आणि रात्री, जेवणानंतर, 3 दिवसांसाठी."
    sent = client.post(
        f"/api/sessions/{sid}/rx/approve",
        json={"items": [item], "advice_codes": ["fluids", "rest"], "follow_up_days": 5}, headers=doc,
    )
    assert sent.status_code == 200, sent.text
    return sid


def test_marathi_prescription_in_state_and_pdf(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _marathi_visit_with_rx(client, doc)
    rx = client.get(f"/api/sessions/{sid}/state").json()["prescription"]
    assert rx["items"][0]["timing_mr"] == "जेवणानंतर"
    assert rx["items"][0]["duration_mr"] == "3 दिवस"
    assert [a["mr"] for a in rx["advice"]] == ["पाणी आणि द्रवपदार्थ जास्त प्या.", "आराम करा."]
    assert rx["follow_up_mr"] == "5 दिवसांनी पुन्हा दाखवा."
    assert rx["follow_up_hi"] == "5 दिन बाद फिर से दिखाइए।"          # Hindi is unchanged
    pdf = client.get(f"/api/sessions/{sid}/prescription.pdf")
    assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
    text, fonts = _pdf_text_and_fonts(pdf.content)
    assert any("Mukta" in f for f in fonts) and not any("Gurmukhi" in f for f in fonts)   # Devanagari fonts
    assert "Paracetamol 500 mg" in text and "Review after 5 days" in text


def test_every_template_has_marathi_text_the_fonts_can_draw() -> None:
    import json

    from fontTools.ttLib import TTFont

    from app.paths import ASSETS_DIR, DATA_DIR
    from app.pdf import _TEXT

    for q in json.loads((DATA_DIR / "consult" / "questions.json").read_text("utf-8")):
        assert q["mr"] and q["verified"] is False
        for o in q.get("options", []):
            assert o["label_mr"]
    advice = [a["mr"] for a in json.loads((DATA_DIR / "consult" / "advice.json").read_text("utf-8"))]
    assert all(advice)
    rx = json.loads((DATA_DIR / "rx" / "rx_templates.json").read_text("utf-8"))
    for section, hi_vals in rx["hi"].items():
        if isinstance(hi_vals, dict):
            assert set(rx["mr"][section]) == set(hi_vals), section
        else:
            assert rx["mr"][section]
    assert rx["verified"]["mr"] is False

    def strings(node):
        if isinstance(node, str):
            yield node
        elif isinstance(node, dict):
            for v in node.values():
                yield from strings(v)
        elif isinstance(node, list):
            for v in node:
                yield from strings(v)

    cmap = TTFont(ASSETS_DIR / "fonts" / "Mukta_400Regular.ttf").getBestCmap()
    chars = {c for t in [*strings(rx["mr"]), *advice, *strings(_TEXT["mr"])] for c in t if not c.isspace()}
    assert not {c for c in chars if ord(c) not in cmap}


def test_marathi_yes_no_and_custom_question_without_a_key(client: TestClient) -> None:
    from app.pipeline.consult import resolve_answer

    assert resolve_answer("yes_no", [], "नाही, ताप नाही") == "no"
    assert resolve_answer("yes_no", [], "होय") == "yes"
    doc = _doctor_headers(client)
    sid = client.post("/api/sessions", json={"name": "सुनील", "age": 40, "language": "mr"}).json()["id"]
    client.post(f"/api/sessions/{sid}/finish")
    q = client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "fever"}, headers=doc).json()
    assert [o["label_mr"] for o in q["options"]] == ["होय", "नाही"]
    state = client.post(f"/api/sessions/{sid}/questions/{q['id']}/answer", json={"code": "no"}).json()
    assert state["status"] == "in_consult"
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["questions"][0]["answer_text"] == "नाही" and hist["questions"][0]["answer_en"] == "No"


def test_doctor_can_close_a_visit_without_a_prescription(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _new_patient(client, name="test")
    client.post(f"/api/sessions/{sid}/finish")
    assert any(e["id"] == sid for e in client.get("/api/doctor/queue", headers=doc).json())

    assert client.post(f"/api/doctor/sessions/{sid}/close").status_code == 401  # doctors only
    r = client.post(f"/api/doctor/sessions/{sid}/close", headers=doc)
    assert r.status_code == 200, r.text

    # Leaves the queue, shows under "completed", and the patient's screen says the visit is closed.
    assert all(e["id"] != sid for e in client.get("/api/doctor/queue", headers=doc).json())
    assert any(e["id"] == sid for e in client.get("/api/doctor/completed", headers=doc).json())
    assert client.get(f"/api/sessions/{sid}/state").json()["status"] == "seen"
    # It does not count as a prescription sent today.
    assert client.get("/api/doctor/stats", headers=doc).json()["done_today"] == 0
    # Closing twice, or asking a question on a closed visit, is refused.
    assert client.post(f"/api/doctor/sessions/{sid}/close", headers=doc).status_code == 409
    assert client.post(f"/api/doctor/sessions/{sid}/questions", json={"template_id": "fever"}, headers=doc).status_code == 409


def test_a_visit_with_a_prescription_cannot_be_closed_again(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _new_patient(client)
    client.post(f"/api/sessions/{sid}/finish")
    item = {"medicine": "Paracetamol", "strength": "500 mg", "dose_count": "1", "form": "tablet", "frequency": "1-0-1",
            "timing": "after_food", "duration_days": 3, "duration_weeks": None}
    assert client.post(f"/api/sessions/{sid}/rx/approve", json={"items": [item]}, headers=doc).status_code == 200
    assert client.post(f"/api/doctor/sessions/{sid}/close", headers=doc).status_code == 409
    assert client.get(f"/api/sessions/{sid}/state").json()["status"] == "done"


# ── Nothing reaches the doctor until the patient presses "send to doctor" ─────

def test_preview_shows_symptoms_but_saves_nothing(client: TestClient) -> None:
    """While the patient speaks, the kiosk only previews each line: highlights, the medicine notice, a short reply.
    The doctor sees nothing, and "बस" does not send the visit: only the button does."""
    doc = _doctor_headers(client)
    sid = _new_patient(client)
    fever = client.post(f"/api/sessions/{sid}/utterances/preview", json={"text": "दो दिन से बुखार है"}).json()
    assert any("बुखार" in m["patient_words"] for m in fever["matches"]) and fever["say"] == "ठीक है, और कुछ?"
    medicine = client.post(f"/api/sessions/{sid}/utterances/preview", json={"text": "दवा बताइए"}).json()
    assert medicine["medicine_request"] is True
    done = client.post(f"/api/sessions/{sid}/utterances/preview", json={"text": "बस"}).json()
    assert done["finished"] is False

    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert hist["transcript"] == [] and hist["findings"] == [] and hist["asked_for_medicine"] is False
    assert client.get(f"/api/sessions/{sid}/state").json()["status"] == "intake"
    # Like every patient-side call, it needs the visit's secret.
    assert client.post(
        f"/api/sessions/{sid}/utterances/preview", json={"text": "बुखार है"}, headers={"X-Visit-Token": "wrong"}
    ).status_code == 404


def test_send_to_doctor_delivers_the_kept_lines_together(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.routers import sessions as sessions_router

    async def fake_translate(text: str, source: str, target: str) -> str | None:
        return {"पेट में दर्द है, दवा बताइए": "Stomach pain, tell me a medicine"}.get(text)

    monkeypatch.setattr(sessions_router, "translate", fake_translate)
    doc = _doctor_headers(client)
    sid = _new_patient(client)
    sent = client.post(f"/api/sessions/{sid}/finish", json={"lines": [
        {"text": "दो दिन से बुखार है", "source": "sarvam", "english_gist": "Fever for two days"},
        {"text": "पेट में दर्द है, दवा बताइए", "source": "typed"},  # typed: no English yet
        {"text": "  ", "source": "typed"},                          # empty lines are skipped
    ]})
    assert sent.status_code == 200, sent.text

    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert [(t["text"], t["english_gist"]) for t in hist["transcript"]] == [
        ("दो दिन से बुखार है", "Fever for two days"),
        ("पेट में दर्द है, दवा बताइए", "Stomach pain, tell me a medicine"),
    ]
    assert {"Fever", "Abdominal pain"} <= {f["label_en"].rstrip("?") for f in hist["findings"]}
    assert hist["asked_for_medicine"] is True
    assert client.get(f"/api/sessions/{sid}/state").json()["status"] == "waiting"


def test_lines_added_while_waiting_wait_for_the_button_too(client: TestClient) -> None:
    doc = _doctor_headers(client)
    sid = _new_patient(client)
    client.post(f"/api/sessions/{sid}/finish", json={"lines": [{"text": "सिर में दर्द है", "english_gist": "Headache"}]})
    client.post(f"/api/doctor/sessions/{sid}/open", headers=doc)
    # Later the patient adds a line and presses send again: it is added, and the visit stays with the doctor.
    client.post(f"/api/sessions/{sid}/finish", json={"lines": [{"text": "बस, और कुछ नहीं", "english_gist": "That's all"}]})
    hist = client.get(f"/api/doctor/sessions/{sid}", headers=doc).json()
    assert [t["text"] for t in hist["transcript"]] == ["सिर में दर्द है", "बस, और कुछ नहीं"]
    assert hist["session"]["status"] == "in_consult"
