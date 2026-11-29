"""Doctor sign-up with an emailed code: start -> verify, plus the limits around it."""
from __future__ import annotations

import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import email_codes as ec
from app.config import check_startup_settings, get_settings
from app.db import get_session
from app.main import app
from app.models import Doctor, EmailCode
from sqlmodel import select

from tests.conftest import SentEmail
from tests.test_api import client  # noqa: F401  (pytest fixture)

START = "/api/auth/doctor/signup/start"
VERIFY = "/api/auth/doctor/signup/verify"
RESEND = "/api/auth/doctor/signup/resend"
PASSWORD = "secret-pass-1"


def _details(email: str = "anil@example.com") -> dict:
    return {"name": "Anil Kumar", "email": email, "password": PASSWORD, "clinic": "PHC Jind"}


_OPEN_SESSIONS: list = []


def _db(client: TestClient):
    """A session on the test database (the one the API is using). Closed after the test: on PostgreSQL an open
    transaction would hold locks that block the next test's table reset."""
    db = next(app.dependency_overrides[get_session]())
    _OPEN_SESSIONS.append(db)
    return db


@pytest.fixture(autouse=True)
def _close_test_sessions():
    yield
    while _OPEN_SESSIONS:
        _OPEN_SESSIONS.pop().close()


def _row(client: TestClient, challenge_id: str) -> EmailCode:
    return _db(client).get(EmailCode, challenge_id)


def _start(client: TestClient, email: str = "anil@example.com") -> str:
    r = client.post(START, json=_details(email))
    assert r.status_code == 202, r.text
    return r.json()["challenge_id"]


def signup_with_code(client: TestClient, sent: list[SentEmail], email: str = "anil@example.com") -> dict:
    """Create a doctor through the real two-step flow. Used by other test files too."""
    cid = _start(client, email)
    r = client.post(VERIFY, json={"challenge_id": cid, "code": sent[-1].code})
    assert r.status_code == 201, r.text
    return r.json()


def test_start_then_verify_creates_the_doctor_once(client: TestClient, sent_emails: list[SentEmail]) -> None:
    r = client.post(START, json=_details())
    assert r.status_code == 202, r.text
    body = r.json()
    assert body["email_masked"] == "a***@example.com"
    assert (body["expires_in"], body["resend_in"]) == (600, 60)
    assert len(sent_emails) == 1 and sent_emails[0].to == "anil@example.com" and not sent_emails[0].existing_account
    code = sent_emails[0].code
    assert len(code) == 6 and code.isdigit()
    # Nothing exists until the code is entered.
    assert not _db(client).exec(select(Doctor).where(Doctor.email == "anil@example.com")).first()

    ok = client.post(VERIFY, json={"challenge_id": body["challenge_id"], "code": f" {code[:3]} {code[3:]} "})
    assert ok.status_code == 201, ok.text
    assert ok.json()["doctor"]["name"] == "Dr. Anil Kumar"
    me = client.get("/api/auth/doctor/me", headers={"Authorization": f"Bearer {ok.json()['token']}"})
    assert me.status_code == 200 and me.json()["clinic"] == "PHC Jind"
    assert _row(client, body["challenge_id"]).consumed_at is not None

    again = client.post(VERIFY, json={"challenge_id": body["challenge_id"], "code": code})
    assert again.status_code == 400  # a code works once
    # And the new account can sign in with the password.
    login = client.post("/api/auth/doctor/login", json={"email": "anil@example.com", "password": PASSWORD})
    assert login.status_code == 200


def test_wrong_codes_count_down_then_lock(client: TestClient, sent_emails: list[SentEmail]) -> None:
    cid = _start(client)
    right = sent_emails[0].code
    wrong = "000000" if right != "000000" else "111111"
    for left in (4, 3, 2, 1, 0):
        r = client.post(VERIFY, json={"challenge_id": cid, "code": wrong})
        assert r.status_code == 400 and r.json()["attempts_left"] == left
    locked = client.post(VERIFY, json={"challenge_id": cid, "code": right})
    assert locked.status_code == 429  # even the right code, after five wrong ones
    assert not _db(client).exec(select(Doctor).where(Doctor.email == "anil@example.com")).first()


def test_expired_code(client: TestClient, sent_emails: list[SentEmail]) -> None:
    cid = _start(client)
    db = _db(client)
    row = db.get(EmailCode, cid)
    row.expires_at = ec.now() - timedelta(seconds=1)
    db.add(row)
    db.commit()
    r = client.post(VERIFY, json={"challenge_id": cid, "code": sent_emails[0].code})
    assert r.status_code == 410 and "expired" in r.json()["detail"]


def test_unknown_challenge_and_bad_input(client: TestClient) -> None:
    r = client.post(VERIFY, json={"challenge_id": "nope", "code": "123456"})
    assert r.status_code == 400 and r.json()["detail"].startswith("That code is not right")
    assert client.post(START, json={**_details(), "password": "short"}).status_code == 422  # 8 characters minimum
    assert client.post(START, json={**_details(), "email": "not-an-email"}).status_code == 422
    assert client.post(START, json={**_details(), "name": " A "}).status_code == 422


def test_resend_rules(client: TestClient, sent_emails: list[SentEmail]) -> None:
    cid = _start(client)
    old = sent_emails[0].code
    too_soon = client.post(RESEND, json={"challenge_id": cid})
    assert too_soon.status_code == 429 and 0 < too_soon.json()["retry_after"] <= 60

    db = _db(client)
    row = db.get(EmailCode, cid)
    row.last_sent_at = ec.now() - timedelta(seconds=61)
    row.attempts = 3
    db.add(row)
    db.commit()
    ok = client.post(RESEND, json={"challenge_id": cid})
    assert ok.status_code == 202 and ok.json() == {"expires_in": 600, "resend_in": 60}
    new = sent_emails[-1].code
    assert len(sent_emails) == 2
    assert _row(client, cid).attempts == 0 and _row(client, cid).send_count == 2

    if new != old:
        assert client.post(VERIFY, json={"challenge_id": cid, "code": old}).status_code == 400
    assert client.post(VERIFY, json={"challenge_id": cid, "code": new}).status_code == 201
    assert client.post(RESEND, json={"challenge_id": cid}).status_code == 400  # consumed
    assert client.post(RESEND, json={"challenge_id": "unknown"}).status_code == 400


def test_one_challenge_can_send_five_codes_only(client: TestClient, sent_emails: list[SentEmail]) -> None:
    cid = _start(client)
    for _ in range(4):
        db = _db(client)
        row = db.get(EmailCode, cid)
        row.last_sent_at = ec.now() - timedelta(seconds=61)
        db.add(row)
        db.commit()
        assert client.post(RESEND, json={"challenge_id": cid}).status_code == 202
    db = _db(client)
    row = db.get(EmailCode, cid)
    row.last_sent_at = ec.now() - timedelta(seconds=61)
    db.add(row)
    db.commit()
    assert row.send_count == 5
    assert client.post(RESEND, json={"challenge_id": cid}).status_code == 429


def test_five_codes_per_email_per_hour(client: TestClient, sent_emails: list[SentEmail]) -> None:
    for _ in range(5):
        assert client.post(START, json=_details()).status_code == 202
    r = client.post(START, json=_details())
    assert r.status_code == 429 and r.json()["retry_after"] > 0
    assert len(sent_emails) == 5  # the sixth sent nothing
    # Another address is not affected.
    assert client.post(START, json=_details("someone.else@example.com")).status_code == 202


def test_twenty_calls_per_ip_per_hour(client: TestClient, sent_emails: list[SentEmail]) -> None:
    for i in range(20):
        assert client.post(START, json=_details(f"user{i}@example.com")).status_code == 202
    r = client.post(START, json=_details("user21@example.com"))
    assert r.status_code == 429 and r.json()["retry_after"] > 0
    assert len(sent_emails) == 20


def test_existing_account_looks_the_same_but_gets_no_code(client: TestClient, sent_emails: list[SentEmail]) -> None:
    client.post("/api/auth/doctor/login", json={"email": "demo@lakshansetu.in", "password": "demo1234"})  # makes the demo doctor
    fresh = client.post(START, json=_details("new.person@example.com"))
    taken = client.post(START, json=_details("demo@lakshansetu.in"))
    assert taken.status_code == fresh.status_code == 202
    assert set(taken.json()) == set(fresh.json())
    assert sent_emails[0].existing_account is False
    assert sent_emails[1].existing_account is True and sent_emails[1].to == "demo@lakshansetu.in"

    row = _row(client, taken.json()["challenge_id"])
    assert row.existing_account and json.loads(row.payload_json) == {}
    # Verifying such a challenge never works, with any code, and never reveals why.
    for code in (sent_emails[1].code, "123456"):
        r = client.post(VERIFY, json={"challenge_id": taken.json()["challenge_id"], "code": code})
        assert r.status_code == 400 and r.json()["detail"].startswith("That code is not right")
    # A resend for it sends the same kind of email.
    db = _db(client)
    row = db.get(EmailCode, taken.json()["challenge_id"])
    row.last_sent_at = ec.now() - timedelta(seconds=61)
    db.add(row)
    db.commit()
    assert client.post(RESEND, json={"challenge_id": taken.json()["challenge_id"]}).status_code == 202
    assert sent_emails[-1].existing_account is True


def test_email_taken_while_waiting(client: TestClient, sent_emails: list[SentEmail]) -> None:
    cid = _start(client)
    db = _db(client)
    db.add(Doctor(name="Dr. Other", email="anil@example.com", password_hash="x"))
    db.commit()
    r = client.post(VERIFY, json={"challenge_id": cid, "code": sent_emails[0].code})
    assert r.status_code == 409 and "Sign in instead" in r.json()["detail"]


def test_database_never_holds_the_code_or_the_password(client: TestClient, sent_emails: list[SentEmail]) -> None:
    cid = _start(client)
    row = _row(client, cid)
    code = sent_emails[0].code
    assert row.code_hash != code and len(row.code_hash) == 64
    assert code not in row.payload_json and PASSWORD not in row.payload_json
    payload = json.loads(row.payload_json)
    assert "password" not in payload and payload["password_hash"].startswith("pbkdf2_sha256$")
    assert ec.code_matches(cid, code, row.code_hash) and not ec.code_matches("another-id", code, row.code_hash)


def test_old_signup_route_is_gone(client: TestClient) -> None:
    r = client.post("/api/auth/doctor/signup", json=_details())
    assert r.status_code == 410 and r.json()["detail"] == "Sign-up now needs an email code. Update the app."


def test_production_without_email_refuses_signup(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    r = client.post(START, json=_details())
    assert r.status_code == 503 and r.json()["detail"] == "Sign-up is not available yet. Email is not set up."
    assert client.post(VERIFY, json={"challenge_id": "x", "code": "123456"}).status_code == 503
    cfg = client.get("/api/config").json()
    assert cfg["email"] is False and cfg["dev_email_log"] is False


def test_production_needs_a_secret_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        check_startup_settings()
    monkeypatch.setenv("SECRET_KEY", "a-real-key")
    monkeypatch.setenv("DEMO_DOCTOR", "0")
    get_settings.cache_clear()
    check_startup_settings()


def test_config_reports_email_state(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = client.get("/api/config").json()
    assert cfg["email"] is False and cfg["dev_email_log"] is True  # development, no SMTP: codes go to the log
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    get_settings.cache_clear()
    cfg = client.get("/api/config").json()
    assert cfg["email"] is True and cfg["dev_email_log"] is False


def test_send_failure_leaves_nothing_behind(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def boom(to: str, code: str, existing_account: bool) -> None:
        raise ec.EmailSendError("down")

    monkeypatch.setattr(ec, "send_code_email", boom)
    r = client.post(START, json=_details())
    assert r.status_code == 502 and "couldn't send the email" in r.json()["detail"]
    assert _db(client).exec(select(EmailCode)).first() is None


def test_old_challenges_are_cleaned_up(client: TestClient, sent_emails: list[SentEmail]) -> None:
    old = _start(client, "old@example.com")
    db = _db(client)
    row = db.get(EmailCode, old)
    row.created_at = ec.now() - timedelta(hours=25)
    row.last_sent_at = row.created_at
    db.add(row)
    db.commit()
    _start(client, "other@example.com")
    assert _db(client).get(EmailCode, old) is None


def test_message_content() -> None:
    normal = ec.build_message("a@example.com", "123456", False)
    assert normal["Subject"] == "123456 is your Lakshan Setu code"
    text = normal.get_body(("plain",)).get_content()
    assert "123456" in text and "expires in 10 minutes" in text
    assert "123456" in normal.get_body(("html",)).get_content()
    existing = ec.build_message("a@example.com", "123456", True)
    assert existing["Subject"] == "Your Lakshan Setu account"
    assert "123456" not in existing.as_string()  # no code in the existing-account email


def test_send_results_are_logged_without_the_code(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, real_send_code_email
) -> None:
    import asyncio
    import smtplib

    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    get_settings.cache_clear()

    # Gmail (here: a stand-in) accepts the message.
    monkeypatch.setattr(ec, "_send_smtp", lambda msg: None)
    with caplog.at_level("INFO", logger="uvicorn.error"):
        asyncio.run(real_send_code_email("maya@gmail.com", "482913", False))
    assert "accepted by smtp.example.com for m***@gmail.com" in caplog.text
    assert "482913" not in caplog.text

    # The server refuses the login: the log says what failed, not the code, the address or the server's message.
    caplog.clear()
    monkeypatch.undo()
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    get_settings.cache_clear()

    def refuse(*_a, **_k):
        raise smtplib.SMTPAuthenticationError(535, b"bad credentials for maya@gmail.com")

    monkeypatch.setattr(smtplib, "SMTP", refuse)
    with caplog.at_level("INFO", logger="uvicorn.error"):
        with pytest.raises(ec.EmailSendError):
            asyncio.run(real_send_code_email("maya@gmail.com", "482913", False))
    assert "was NOT sent: SMTPAuthenticationError" in caplog.text and "m***@gmail.com" in caplog.text
    assert "482913" not in caplog.text and "bad credentials" not in caplog.text and "maya@" not in caplog.text
