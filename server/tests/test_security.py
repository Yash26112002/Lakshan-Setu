"""Security regression tests: what a stranger must NOT be able to do. Each one is an attack that worked before."""
from __future__ import annotations

import os
import re
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine as sa_create_engine, text
from sqlmodel import Session, SQLModel, select

from app import visit_auth
from app.auth import TOKEN_LIFETIME, hash_token, purge_stale_tokens
from app.config import check_startup_settings, doctor_signup_allowed, get_settings
from app.db import get_session, harden_postgres, normalise_url
from app.main import app
from app.models import AuthToken, Doctor, EmailCode, Session as PatientSession
from tests.conftest import SentEmail
from tests.test_api import VisitAwareClient, _doctor_headers, client  # noqa: F401  (pytest fixture)

NO_SECRET = {"X-Visit-Token": ""}  # the client sends this instead of the visit's own secret
RX_ITEM = {"medicine": "Paracetamol", "strength": "500 mg", "dose_count": "1", "form": "tablet", "frequency": "1-0-1",
           "timing": "after_food", "duration_days": 3, "duration_weeks": None}


@pytest.fixture()
def db(client: TestClient):  # noqa: F811
    session = next(app.dependency_overrides[get_session]())
    yield session
    session.close()


def _visit(client: TestClient, name: str = "कमला") -> int:
    r = client.post("/api/sessions", json={"name": name, "age": 40, "sex": "F"})
    assert r.status_code == 201, r.text
    assert len(r.json()["visit_token"]) >= 30  # a real secret, returned once
    return r.json()["id"]


def _prescribed_visit(client: TestClient) -> tuple[int, dict[str, str]]:
    doctor = _doctor_headers(client)
    sid = _visit(client)
    client.post(f"/api/sessions/{sid}/utterances", json={"text": "दो दिन से बुखार है", "source": "typed"})
    client.post(f"/api/sessions/{sid}/finish")
    assert client.post(f"/api/sessions/{sid}/rx/approve", json={"items": [RX_ITEM]}, headers=doctor).status_code == 200
    return sid, doctor


# ── 1. A visit's number is not enough ─────────────────────────────────────────

def test_a_visit_number_alone_opens_nothing(client: TestClient) -> None:  # noqa: F811
    victim, other = _visit(client, "Victim"), _visit(client, "Other")
    other_secret = client.visit_tokens[other]
    attempts = {
        "no secret": NO_SECRET,
        "a made-up secret": {"X-Visit-Token": "x" * 32},
        "another visit's secret": {"X-Visit-Token": other_secret},
    }
    calls = [
        ("GET", f"/api/sessions/{victim}/state", None),
        ("POST", f"/api/sessions/{victim}/utterances", {"text": "I am the attacker", "source": "typed"}),
        ("POST", f"/api/sessions/{victim}/finish", None),
        ("POST", f"/api/sessions/{victim}/questions/1/answer", {"text": "yes"}),
        ("GET", f"/api/sessions/{victim}/rx", None),
        ("POST", f"/api/sessions/{victim}/prescription-link", None),
    ]
    for label, headers in attempts.items():
        for method, path, body in calls:
            r = client.request(method, path, json=body, headers=headers)
            assert r.status_code == 404, f"{method} {path} with {label} answered {r.status_code}"
            assert r.json() == {"detail": "Session not found"}  # the same words as a visit that does not exist
    # Nothing the attacker tried changed the victim's visit.
    assert client.get(f"/api/sessions/{victim}/state").json()["status"] == "intake"
    # A visit that does not exist answers identically, so the numbers that are real cannot be told apart.
    ghost = client.get("/api/sessions/9999/state", headers=NO_SECRET)
    assert ghost.status_code == 404 and ghost.json() == {"detail": "Session not found"}
    # The visit's own secret still works.
    assert client.get(f"/api/sessions/{victim}/state").status_code == 200


def test_visits_made_before_secrets_existed_are_closed_to_the_patient_side(client: TestClient, db: Session) -> None:  # noqa: F811
    doctor = _doctor_headers(client)
    old = PatientSession(token_no=77, name="Old visit", age=50, visit_token_hash="")
    db.add(old)
    db.commit()
    db.refresh(old)
    for header in (NO_SECRET, {"X-Visit-Token": "anything"}):
        assert client.get(f"/api/sessions/{old.id}/state", headers=header).status_code == 404
    assert client.get(f"/api/doctor/sessions/{old.id}", headers=doctor).status_code == 200  # the doctor still can


def test_the_database_keeps_only_a_hash_of_the_visit_secret(client: TestClient, db: Session) -> None:  # noqa: F811
    sid = _visit(client)
    secret = client.visit_tokens[sid]
    stored = db.get(PatientSession, sid).visit_token_hash
    assert stored != secret and re.fullmatch(r"[0-9a-f]{64}", stored)
    assert stored == visit_auth.hash_secret(secret)


# ── 2. The prescription PDF opens only through a short-lived signed link ──────

def test_prescription_pdf_needs_a_signed_link(client: TestClient) -> None:  # noqa: F811
    sid, doctor = _prescribed_visit(client)
    other = _visit(client, "Other")

    assert client.get(f"/api/sessions/{sid}/prescription.pdf").status_code == 200  # (the test client fetches a link)
    assert client.get(f"/api/sessions/{sid}/prescription.pdf", params={}).status_code == 200

    # A bare address, a guessed signature, or an edited one open nothing.
    raw = client.__class__.__bases__[0].request  # the plain TestClient, without the helper
    assert raw(client, "GET", f"/api/sessions/{sid}/prescription.pdf").status_code == 422
    link = client.post(f"/api/sessions/{sid}/prescription-link").json()
    assert link["expires_in"] == 300 and link["url"].startswith(f"/api/sessions/{sid}/prescription.pdf?exp=")
    good = raw(client, "GET", link["url"])
    assert good.status_code == 200 and good.headers["content-type"] == "application/pdf"
    exp = re.search(r"exp=(\d+)", link["url"]).group(1)
    assert raw(client, "GET", f"/api/sessions/{sid}/prescription.pdf?exp={exp}&sig={'0' * 64}").status_code == 404
    assert raw(client, "GET", link["url"][:-1] + ("0" if link["url"][-1] != "0" else "1")).status_code == 404
    # A link is for one visit only: the same signature on another visit's number does not work.
    assert raw(client, "GET", link["url"].replace(f"/sessions/{sid}/", f"/sessions/{other}/")).status_code == 404

    # Asking for a link needs the visit's secret or a doctor's sign-in.
    assert client.post(f"/api/sessions/{sid}/prescription-link", headers=NO_SECRET).status_code == 404
    assert client.post(f"/api/sessions/{sid}/prescription-link", headers={"X-Visit-Token": client.visit_tokens[other]}).status_code == 404
    as_doctor = client.post(f"/api/sessions/{sid}/prescription-link", headers={**NO_SECRET, **doctor})
    assert as_doctor.status_code == 200
    assert client.post(f"/api/sessions/{sid}/prescription-link", headers={**NO_SECRET, "Authorization": "Bearer nonsense"}).status_code == 404
    # No prescription yet: no link.
    assert client.post(f"/api/sessions/{other}/prescription-link").status_code == 404


def test_prescription_link_expires_after_five_minutes(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    sid, _ = _prescribed_visit(client)
    raw = client.__class__.__bases__[0].request
    url = client.post(f"/api/sessions/{sid}/prescription-link").json()["url"]
    assert raw(client, "GET", url).status_code == 200
    later = time.time() + visit_auth.LINK_LIFETIME + 5
    monkeypatch.setattr(visit_auth.time, "time", lambda: later)
    expired = raw(client, "GET", url)
    assert expired.status_code == 410 and "expired" in expired.json()["detail"]


# ── 3. Speech costs money: only a real visit or a doctor ──────────────────────

def test_speech_endpoints_refuse_wrong_credentials_and_limit_strangers(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    a, b = _visit(client, "A"), _visit(client, "B")
    token_a = client.visit_tokens[a]
    no_key = 501  # past the sign-in check: the test server has no Sarvam key
    for path in ("/api/stt", "/api/tts"):
        # Credentials that are presented but wrong are refused outright (never treated as a stranger).
        assert client.post(path, headers={"X-Visit-Id": str(a), "X-Visit-Token": "wrong"}).status_code == 401
        assert client.post(path, headers={"X-Visit-Id": str(b), "X-Visit-Token": token_a}).status_code == 401  # A's secret, B's id
        assert client.post(path, headers={"X-Visit-Id": "9999", "X-Visit-Token": token_a}).status_code == 401
        assert client.post(path, headers={"X-Visit-Id": str(a)}).status_code == 401  # an id with no secret
        assert client.post(path, headers={"Authorization": "Bearer nonsense"}).status_code == 401
        # Real credentials pass.
        assert client.post(path, headers={"X-Visit-Id": str(a), "X-Visit-Token": token_a}).status_code == no_key
        assert client.post(path, headers=_doctor_headers(client)).status_code == no_key
    # A stranger (no credentials) may make the small requests the details screen needs, before any visit exists:
    # the Listen button (one sentence) and the microphone beside the name field (a few seconds of audio).
    assert client.post("/api/tts", json={"text": "नमस्ते! अपना नाम और उम्र बताइए।", "lang": "hi"}).status_code == no_key
    assert client.post("/api/stt", files={"file": ("a.wav", b"RIFF" + b"0" * 1000, "audio/wav")}, data={"language": "hi"}).status_code == no_key
    # ...but nothing bigger: a long text or a long recording needs a visit or a doctor.
    long_text = client.post("/api/tts", json={"text": "x" * (speech.ANON_MAX_TTS_CHARS + 1), "lang": "hi"})
    assert long_text.status_code == 401 and "Start a visit" in long_text.json()["detail"]
    assert client.post("/api/tts", json={"text": "x" * (speech.ANON_MAX_TTS_CHARS + 1), "lang": "hi"}, headers=_doctor_headers(client)).status_code == no_key
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    get_settings.cache_clear()
    long_clip = {"file": ("a.wav", b"R" * (speech.ANON_MAX_AUDIO_BYTES + 1024), "audio/wav")}
    stranger = client.post("/api/stt", files=long_clip, data={"language": "hi"})
    assert stranger.status_code == 413 and "too long" in stranger.json()["detail"]
    # The same clip is fine for a kiosk with a visit (its own, larger cap).
    visit_headers = {"X-Visit-Id": str(a), "X-Visit-Token": token_a}
    monkeypatch.setattr(speech, "transcribe", _fake_transcribe)
    monkeypatch.setattr(speech, "translate_to_english", _fake_transcribe)
    assert client.post("/api/stt", files=long_clip, data={"language": "hi"}, headers=visit_headers).status_code == 200


async def _fake_transcribe(*_a, **_k):
    return "ok"


# ── 4. Only approved addresses may become doctors ─────────────────────────────

ALLOWED = "example-hospital.org, doctor.one@gmail.com doctor.two@gmail.com"


def _allow(monkeypatch: pytest.MonkeyPatch, value: str = ALLOWED, env: str | None = None) -> None:
    monkeypatch.setenv("DOCTOR_ALLOWED_EMAILS", value)
    if env:
        monkeypatch.setenv("APP_ENV", env)
    get_settings.cache_clear()


@pytest.mark.parametrize(
    "email, expected",
    [
        ("dr.sharma@example-hospital.org", True),
        ("DR.ANITA@Example-Hospital.org", True),
        ("doctor.one@gmail.com", True),
        ("Doctor.Two@Gmail.com", True),
        ("someone.else@gmail.com", False),
        ("doctor.one@gmail.com.evil.io", False),  # an approved address as a prefix
        ("x@evilexample-hospital.org", False),  # a domain that merely ends the same way
        ("x@example-hospital.org.evil.io", False),  # a domain that merely starts the same way
        ("x@mail.example-hospital.org", False),  # a sub-domain is not the listed domain
        ("doctor.one+extra@gmail.com", False),
        ("", False),
        ("not-an-email", False),
    ],
)
def test_allowlist_matches_exact_addresses_and_whole_domains(
    monkeypatch: pytest.MonkeyPatch, email: str, expected: bool
) -> None:
    _allow(monkeypatch)
    assert doctor_signup_allowed(email) is expected


def test_allowlist_accepts_the_at_sign_form_and_commas_or_spaces(monkeypatch: pytest.MonkeyPatch) -> None:
    _allow(monkeypatch, "@clinic.in,a@b.com\nc@d.org")
    assert [doctor_signup_allowed(e) for e in ("x@clinic.in", "a@b.com", "c@d.org", "x@other.in")] == [True, True, True, False]


def test_no_list_means_open_in_development_and_closed_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    assert doctor_signup_allowed("anyone@example.com") is True  # development, no list
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    assert doctor_signup_allowed("anyone@example.com") is False  # production, no list: closed
    _allow(monkeypatch, env="production")
    assert doctor_signup_allowed("dr@example-hospital.org") is True


START, VERIFY, RESEND = (f"/api/auth/doctor/signup/{x}" for x in ("start", "verify", "resend"))


def _signup(client: TestClient, email: str) -> dict:
    return {"name": "Some Doctor", "email": email, "password": "a-long-password"}


def test_only_approved_addresses_can_finish_signing_up(
    client: TestClient, sent_emails: list[SentEmail], monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    _allow(monkeypatch)
    ok = client.post(START, json=_signup(client, "dr.new@example-hospital.org"))
    assert ok.status_code == 202 and len(sent_emails) == 1 and sent_emails[0].code
    verified = client.post(VERIFY, json={"challenge_id": ok.json()["challenge_id"], "code": sent_emails[0].code})
    assert verified.status_code == 201
    assert client.get("/api/doctor/queue", headers={"Authorization": f"Bearer {verified.json()['token']}"}).status_code == 200

    # A stranger gets the same answer, but no email, and no code can ever work.
    sent_emails.clear()
    stranger = client.post(START, json=_signup(client, "mallory@example.com"))
    assert stranger.status_code == 202 and set(stranger.json()) == set(ok.json())
    assert stranger.json()["email_masked"] == "m***@example.com"
    assert sent_emails == []
    cid = stranger.json()["challenge_id"]
    for code in ("000000", "123456", "999999"):
        r = client.post(VERIFY, json={"challenge_id": cid, "code": code})
        assert r.status_code == 400 and r.json()["detail"].startswith("That code is not right")
    # Asking for a new code sends nothing either (it must not tell a stranger "you already have an account").
    row = db_row(client, cid)
    row.last_sent_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    commit(client, row)
    assert client.post(RESEND, json={"challenge_id": cid}).status_code == 202
    assert sent_emails == []
    assert not Session_has_doctor(client, "mallory@example.com")


def test_an_address_taken_off_the_list_cannot_finish(
    client: TestClient, sent_emails: list[SentEmail], monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    _allow(monkeypatch)
    start = client.post(START, json=_signup(client, "dr.late@example-hospital.org"))
    _allow(monkeypatch, "doctor.two@gmail.com")  # the list changes before the code is entered
    r = client.post(VERIFY, json={"challenge_id": start.json()["challenge_id"], "code": sent_emails[0].code})
    assert r.status_code == 400


def test_an_existing_doctor_off_the_list_is_still_told_to_sign_in(
    client: TestClient, sent_emails: list[SentEmail], monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    _doctor_headers(client)  # makes the demo doctor, whose address is not on the list
    _allow(monkeypatch)
    assert client.post(START, json=_signup(client, "demo@lakshansetu.in")).status_code == 202
    assert len(sent_emails) == 1 and sent_emails[0].existing_account is True


def db_row(client: TestClient, challenge_id: str) -> EmailCode:
    session = next(app.dependency_overrides[get_session]())
    _keep.append(session)
    return session.get(EmailCode, challenge_id)


def commit(client: TestClient, row) -> None:
    session = Session.object_session(row)
    session.add(row)
    session.commit()


def Session_has_doctor(client: TestClient, email: str) -> bool:
    session = next(app.dependency_overrides[get_session]())
    _keep.append(session)
    return session.exec(select(Doctor).where(Doctor.email == email)).first() is not None


_keep: list[Session] = []


@pytest.fixture(autouse=True)
def _close_sessions():
    yield
    while _keep:
        _keep.pop().close()


def test_the_demo_doctor_cannot_be_on_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "a-real-key")
    monkeypatch.setenv("DEMO_DOCTOR", "1")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="DEMO_DOCTOR=0"):
        check_startup_settings()
    monkeypatch.setenv("DEMO_DOCTOR", "0")
    get_settings.cache_clear()
    check_startup_settings()  # fine once it is off


# ── 5. Sign-in tokens are hashed and expire ───────────────────────────────────

def test_sign_in_tokens_are_stored_hashed_and_expire(client: TestClient, db: Session) -> None:  # noqa: F811
    login = client.post("/api/auth/doctor/login", json={"email": "demo@lakshansetu.in", "password": "demo1234"})
    token = login.json()["token"]
    row = db.exec(select(AuthToken)).all()[-1]
    assert row.token != token and row.token == hash_token(token) and re.fullmatch(r"[0-9a-f]{64}", row.token)
    assert token not in {r.token for r in db.exec(select(AuthToken)).all()}  # the real token is nowhere in the table
    lifetime = row.expires_at.replace(tzinfo=timezone.utc) - row.created_at.replace(tzinfo=timezone.utc)
    assert lifetime == TOKEN_LIFETIME == timedelta(hours=24)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/doctor/me", headers=headers).status_code == 200
    # The stored hash is not itself a working token.
    assert client.get("/api/auth/doctor/me", headers={"Authorization": f"Bearer {row.token}"}).status_code == 401

    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)  # a day passes
    db.add(row)
    db.commit()
    expired = client.get("/api/auth/doctor/me", headers=headers)
    assert expired.status_code == 401 and "expired" in expired.json()["detail"]
    assert db.get(AuthToken, hash_token(token)) is None  # and it is deleted


def test_logout_ends_the_token(client: TestClient) -> None:  # noqa: F811
    headers = _doctor_headers(client)
    assert client.get("/api/auth/doctor/me", headers=headers).status_code == 200
    client.post("/api/auth/doctor/logout", headers=headers)
    assert client.get("/api/auth/doctor/me", headers=headers).status_code == 401


def test_startup_removes_expired_and_old_format_tokens(client: TestClient, db: Session) -> None:  # noqa: F811
    doctor_id = db.exec(select(Doctor)).first()
    if doctor_id is None:
        _doctor_headers(client)
        doctor_id = db.exec(select(Doctor)).first()
    now = datetime.now(timezone.utc)
    db.add(AuthToken(token="plain-text-token-from-an-older-build", doctor_id=doctor_id.id, expires_at=None))
    db.add(AuthToken(token=hash_token("expired"), doctor_id=doctor_id.id, expires_at=now - timedelta(hours=1)))
    db.add(AuthToken(token=hash_token("valid"), doctor_id=doctor_id.id, expires_at=now + timedelta(hours=1)))
    db.commit()
    assert purge_stale_tokens(db) == 2
    left = {r.token for r in db.exec(select(AuthToken)).all()}
    assert hash_token("valid") in left and hash_token("expired") not in left and "plain-text-token-from-an-older-build" not in left


# ── 6. Row level security (PostgreSQL only) ───────────────────────────────────

@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL", "").startswith(("postgres", "postgresql")),
    reason="row level security exists only on PostgreSQL: run with TEST_DATABASE_URL set to a throwaway local database",
)
def test_postgres_startup_turns_on_row_level_security_and_removes_public_access() -> None:
    engine = sa_create_engine(normalise_url(os.environ["TEST_DATABASE_URL"]))
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with engine.begin() as conn:  # stand-ins for Supabase's public roles, with the broad access it hands out
        for role in ("anon", "authenticated"):
            conn.execute(text(f"DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{role}') THEN CREATE ROLE {role} NOLOGIN; END IF; END $$"))
            conn.execute(text(f"GRANT ALL ON ALL TABLES IN SCHEMA public TO {role}"))
    tables = [t.name for t in SQLModel.metadata.sorted_tables]
    with engine.connect() as conn:
        assert conn.execute(text("select has_table_privilege('anon', 'public.sessions', 'SELECT')")).scalar() is True

    harden_postgres(engine)
    harden_postgres(engine)  # safe to repeat

    with engine.connect() as conn:
        enabled = dict(conn.execute(text("select tablename, rowsecurity from pg_tables where schemaname='public'")).all())
        assert all(enabled[t] for t in tables), enabled
        for role in ("anon", "authenticated"):
            for t in tables:
                for priv in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                    assert conn.execute(text("select has_table_privilege(:r, :t, :p)"), {"r": role, "t": f"public.{t}", "p": priv}).scalar() is False
        # The owner (the app) still reads its own tables.
        assert conn.execute(text("select count(*) from sessions")).scalar() == 0


# ═════════════════════════════ Phase 2: limits, size caps, headers ═════════════════════════════

import httpx  # noqa: E402

from app import ratelimit as rl  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import RateEvent  # noqa: E402
from app.routers import speech  # noqa: E402
from app.routers.auth import LOGIN_WINDOW  # noqa: E402
from app.security import JSON_LIMIT, audio_limit  # noqa: E402

LOGIN = "/api/auth/doctor/login"


def _login(client: TestClient, email: str, password: str):
    return client.post(LOGIN, json={"email": email, "password": password})


def test_guessing_one_account_is_stopped_after_ten_wrong_passwords(client: TestClient) -> None:  # noqa: F811
    _doctor_headers(client)  # makes the demo doctor
    for _ in range(10):
        assert _login(client, "demo@lakshansetu.in", "wrong").status_code == 401
    locked = _login(client, "demo@lakshansetu.in", "demo1234")  # even the right password waits now
    assert locked.status_code == 429
    assert 0 < locked.json()["retry_after"] <= LOGIN_WINDOW.total_seconds() and "Try again in" in locked.json()["detail"]
    assert locked.json()["detail"].startswith("Too many wrong sign-in attempts")


def test_a_right_password_clears_that_accounts_count(client: TestClient) -> None:  # noqa: F811
    _doctor_headers(client)
    for _ in range(9):
        assert _login(client, "demo@lakshansetu.in", "wrong").status_code == 401
    assert _login(client, "demo@lakshansetu.in", "demo1234").status_code == 200
    for _ in range(9):  # a fresh allowance, not the 1 left over
        assert _login(client, "demo@lakshansetu.in", "wrong").status_code == 401


def test_trying_many_accounts_from_one_address_is_stopped(client: TestClient) -> None:  # noqa: F811
    # 30 wrong sign-ins from one address, each for a different account, so no single account hits its own limit.
    codes = [_login(client, f"person{i}@example.com", "wrong").status_code for i in range(31)]
    assert codes[:30] == [401] * 30 and codes[30] == 429
    assert _login(client, "someone.else@example.com", "wrong").status_code == 429  # the whole address waits


def test_a_guess_spread_over_many_addresses_hits_the_account_ceiling(client: TestClient, db: Session) -> None:  # noqa: F811
    key = rl.hashed("target@example.com")
    for _ in range(50):
        rl.record(db, "login-email", key)
    assert _login(client, "target@example.com", "wrong").status_code == 429
    assert _login(client, "other@example.com", "wrong").status_code == 401  # other accounts are untouched


def test_the_limit_tables_hold_no_emails_or_addresses(client: TestClient, db: Session) -> None:  # noqa: F811
    _login(client, "someone@example.com", "wrong")
    client.post("/api/sessions", json={"name": "A", "age": 30})
    rows = db.exec(select(RateEvent)).all()
    assert rows and all(re.fullmatch(r"[0-9a-f]{32}", r.key) for r in rows)
    assert not any("someone" in r.key or "testclient" in r.key for r in rows)


def test_one_address_cannot_start_unlimited_visits(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("MAX_NEW_VISITS_PER_HOUR", "3")
    get_settings.cache_clear()
    for _ in range(3):
        assert client.post("/api/sessions", json={"name": "A", "age": 30}).status_code == 201
    r = client.post("/api/sessions", json={"name": "A", "age": 30})
    assert r.status_code == 429 and 0 < r.json()["retry_after"] <= 3600 and r.headers["retry-after"]
    assert r.json()["detail"] == "Too many visits started from here. Try again later."


def test_the_default_visit_limit_leaves_room_for_a_busy_clinic() -> None:
    assert get_settings().max_new_visits_per_hour == 120


def test_speech_calls_are_limited_per_visit_and_per_doctor(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setattr(speech, "SPEECH_LIMITS", {"visit": {"stt": 2, "tts": 3}, "doctor": {"stt": 1, "tts": 1}, "anon": {"stt": 2, "tts": 2}})
    a, b = _visit(client, "A"), _visit(client, "B")
    ha = {"X-Visit-Id": str(a), "X-Visit-Token": client.visit_tokens[a]}
    hb = {"X-Visit-Id": str(b), "X-Visit-Token": client.visit_tokens[b]}
    assert [client.post("/api/stt", headers=ha).status_code for _ in range(3)] == [501, 501, 429]  # 501: no key, past the checks
    limited = client.post("/api/stt", headers=ha)
    assert limited.status_code == 429 and limited.headers["retry-after"] and "type instead" in limited.json()["detail"]
    assert [client.post("/api/tts", headers=ha).status_code for _ in range(4)] == [501, 501, 501, 429]  # tts counted separately
    assert client.post("/api/stt", headers=hb).status_code == 501  # another visit has its own allowance
    doctor = _doctor_headers(client)
    assert [client.post("/api/stt", headers=doctor).status_code for _ in range(2)] == [501, 429]
    # Strangers share one small allowance per address, separate from every visit's and doctor's.
    assert [client.post("/api/tts", json={"text": "hi", "lang": "hi"}).status_code for _ in range(3)] == [501, 501, 429]
    assert client.post("/api/tts", json={"text": "hi", "lang": "hi"}, headers=ha).status_code == 429  # visit A: its own count, used up
    assert client.post("/api/tts", json={"text": "hi", "lang": "hi"}, headers=hb).status_code == 501  # visit B: unaffected by the strangers


def test_text_a_stranger_can_send_has_a_size_cap(client: TestClient) -> None:  # noqa: F811
    sid = _visit(client)
    ok = client.post(f"/api/sessions/{sid}/utterances", json={"text": "बुखार " * 320, "source": "typed"})  # 1,920 characters: a long speaker
    assert ok.status_code == 200
    too_long = client.post(f"/api/sessions/{sid}/utterances", json={"text": "x" * 2001, "source": "typed"})
    assert too_long.status_code == 422
    assert client.post(f"/api/sessions/{sid}/utterances", json={"text": "x", "english_gist": "y" * 4001}).status_code == 422
    assert client.post(f"/api/sessions/{sid}/questions/1/answer", json={"text": "x" * 2001}).status_code == 422
    doctor = _doctor_headers(client)
    assert client.post("/api/tts", json={"text": "x" * 2501, "lang": "hi"}, headers=doctor).status_code == 422
    assert client.post("/api/tts", json={"text": "x" * 2500, "lang": "hi"}, headers=doctor).status_code == 501  # passes validation
    assert client.post(f"/api/doctor/sessions/{sid}/questions", json={"text_en": "x" * 501}, headers=doctor).status_code == 422
    assert client.post("/api/sessions", json={"name": "x" * 81, "age": 30}).status_code == 422


def test_a_huge_request_body_is_refused_before_it_is_read(client: TestClient) -> None:  # noqa: F811
    body = b'{"name": "' + b"a" * (JSON_LIMIT + 10) + b'", "age": 30}'
    r = client.post("/api/sessions", content=body, headers={"Content-Type": "application/json"})
    assert r.status_code == 413 and r.json() == {"detail": "That request is too large."}
    assert "content-security-policy" in r.headers  # the refusal itself carries the browser protections

    def pieces():  # no declared size: counted as it arrives
        for _ in range(JSON_LIMIT // 1024 + 5):
            yield b"a" * 1024

    assert client.post("/api/sessions", content=pieces(), headers={"Content-Type": "application/json"}).status_code == 413
    # A normal request is untouched.
    assert client.post("/api/sessions", json={"name": "A", "age": 30}).status_code == 201


def test_audio_uploads_have_a_size_cap(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    get_settings.cache_clear()
    doctor = _doctor_headers(client)
    huge = {"file": ("a.wav", b"R" * (audio_limit() + 1024), "audio/wav")}
    assert client.post("/api/stt", files=huge, data={"language": "en"}, headers=doctor).status_code == 413  # refused outright
    over_route_cap = {"file": ("a.wav", b"R" * (speech.max_audio_bytes() + 1024), "audio/wav")}  # under 6 MB, over 5 MB
    r = client.post("/api/stt", files=over_route_cap, data={"language": "en"}, headers=doctor)
    assert r.status_code == 413 and "too long" in r.json()["detail"]


def test_what_sarvam_said_is_not_passed_on_to_callers(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    get_settings.cache_clear()
    doctor = _doctor_headers(client)
    request = httpx.Request("POST", "https://api.sarvam.ai/speech-to-text")

    async def upstream_error(*_a, **_k):
        raise httpx.HTTPStatusError("bad", request=request, response=httpx.Response(500, text="SECRET-UPSTREAM-BODY key=abc123"))

    async def network_error(*_a, **_k):
        raise httpx.ConnectError("could not reach api.sarvam.ai (internal-host-7)")

    monkeypatch.setattr(speech, "transcribe", upstream_error)
    r = client.post("/api/stt", files={"file": ("a.wav", b"RIFF", "audio/wav")}, data={"language": "en"}, headers=doctor)
    assert r.status_code == 502 and r.json()["detail"] == "The speech service had a problem. Try again, or type instead."
    assert "SECRET" not in r.text and "abc123" not in r.text
    monkeypatch.setattr(speech, "text_to_speech", network_error)
    r = client.post("/api/tts", json={"text": "hello", "lang": "hi"}, headers=doctor)
    assert r.status_code == 502 and "internal-host" not in r.text and "sarvam" not in r.text.lower()


def test_pages_and_answers_carry_browser_protections(client: TestClient) -> None:  # noqa: F811
    for path in ("/", "/api/health"):
        h = client.get(path).headers
        assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "SAMEORIGIN"
        assert h["referrer-policy"] == "same-origin" and "microphone=(self)" in h["permissions-policy"]
        csp = h["content-security-policy"]
        for part in ("default-src 'self'", "script-src 'self'", "frame-ancestors 'self'", "frame-src 'self'", "object-src 'none'", "base-uri 'self'"):
            assert part in csp, part
        assert "unsafe-eval" not in csp and "script-src 'self' 'unsafe-inline'" not in csp
        assert "strict-transport-security" not in h  # development: not on HTTPS


def test_production_adds_hsts_and_turns_the_api_docs_off(monkeypatch: pytest.MonkeyPatch) -> None:
    dev = TestClient(create_app())
    assert dev.get("/openapi.json").json()["info"]["title"] == "Lakshan Setu"
    docs = dev.get("/docs")
    assert docs.status_code == 200 and "swagger" in docs.text.lower() and "content-security-policy" not in docs.headers

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEMO_DOCTOR", "0")
    get_settings.cache_clear()
    with TestClient(create_app()) as prod:
        health = prod.get("/api/health")
        assert health.headers["strict-transport-security"].startswith("max-age=31536000")
        for path in ("/docs", "/redoc", "/openapi.json"):
            r = prod.get(path)
            assert "swagger" not in r.text.lower() and '"paths"' not in r.text  # the app's own page, or nothing: never the docs


def test_old_rate_events_are_removed(client: TestClient, db: Session) -> None:  # noqa: F811
    old = datetime.now(timezone.utc) - timedelta(hours=25)
    db.add(RateEvent(bucket="login-ip", key="a" * 32, created_at=old))
    db.add(RateEvent(bucket="login-ip", key="b" * 32, created_at=datetime.now(timezone.utc)))
    db.commit()
    rl.purge_old(db)
    assert [r.key for r in db.exec(select(RateEvent)).all()] == ["b" * 32]


# ═════════════════════════════ Phase 3: found by the second review ═════════════════════════════

def test_the_signup_address_limit_is_shared_by_every_app_instance(client: TestClient) -> None:  # noqa: F811
    # It used to live in one process's memory, so on a host that runs many short-lived instances (Vercel) it limited
    # nothing. Now it is in the database: a second, separate app instance sees the same count.
    for i in range(20):
        assert client.post(START, json=_signup(client, f"user{i}@example.com")).status_code == 202
    other_instance = create_app()
    other_instance.dependency_overrides[get_session] = app.dependency_overrides[get_session]
    with VisitAwareClient(other_instance) as second:
        r = second.post(START, json=_signup(second, "user21@example.com"))
        assert r.status_code == 429 and r.json()["retry_after"] > 0


def _burst(client: TestClient, headers: dict[str, str], n: int) -> list[int]:
    return [client.post("/api/sessions", json={"name": "A", "age": 30}, headers=headers).status_code for _ in range(n)]


def test_a_forged_forwarded_address_does_not_buy_a_fresh_allowance(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("MAX_NEW_VISITS_PER_HOUR", "2")
    get_settings.cache_clear()
    # No CLIENT_IP_HEADER is set: whatever a visitor writes in these headers is ignored.
    codes = [
        client.post("/api/sessions", json={"name": "A", "age": 30}, headers={"X-Forwarded-For": f"203.0.113.{i}", "X-Real-IP": f"198.51.100.{i}"}).status_code
        for i in range(4)
    ]
    assert codes == [201, 201, 429, 429]


def test_behind_a_trusted_proxy_each_visitor_gets_their_own_allowance(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("MAX_NEW_VISITS_PER_HOUR", "2")
    monkeypatch.setenv("CLIENT_IP_HEADER", "X-Vercel-Forwarded-For")  # any capitalisation
    get_settings.cache_clear()
    a, b = {"x-vercel-forwarded-for": "203.0.113.7"}, {"x-vercel-forwarded-for": "203.0.113.8, 10.1.1.1"}
    assert _burst(client, a, 3) == [201, 201, 429]  # visitor A uses theirs up
    assert _burst(client, b, 3) == [201, 201, 429]  # visitor B is unaffected (first address in the list)
    assert _burst(client, a, 1) == [429]


def test_a_garbage_address_header_falls_back_to_the_connection(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("MAX_NEW_VISITS_PER_HOUR", "2")
    monkeypatch.setenv("CLIENT_IP_HEADER", "x-vercel-forwarded-for")
    get_settings.cache_clear()
    codes = [
        client.post("/api/sessions", json={"name": "A", "age": 30}, headers={"x-vercel-forwarded-for": junk}).status_code
        for junk in ("not-an-ip", "<script>", "", "999.1.1.1")
    ]
    assert codes == [201, 201, 429, 429]  # no way to mint a new bucket with nonsense


def test_signing_in_to_an_unknown_account_does_the_same_work_as_a_known_one(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    from app.routers import auth as auth_router

    _doctor_headers(client)  # the demo doctor exists
    checks: list[str] = []
    real = auth_router.verify_password

    def spy(password: str, stored: str) -> bool:
        checks.append(stored)
        return real(password, stored)

    monkeypatch.setattr(auth_router, "verify_password", spy)
    assert _login(client, "nobody@example.com", "whatever").status_code == 401
    assert _login(client, "demo@lakshansetu.in", "wrong").status_code == 401
    assert len(checks) == 2  # a password check ran both times
    assert checks[0].startswith("pbkdf2_sha256$200000$") and checks[0] != checks[1]  # a real hash that matches nobody


# ═════════════════════════════ Phase 3: settings for hosts like Vercel ═════════════════════════════

def test_the_audio_cap_can_be_set_under_a_hosts_body_limit(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    monkeypatch.setenv("MAX_AUDIO_MB", "1")  # e.g. Vercel's 4.5 MB request limit -> MAX_AUDIO_MB=4
    get_settings.cache_clear()
    assert speech.max_audio_bytes() == 1024 * 1024 and audio_limit() == 2 * 1024 * 1024
    doctor = _doctor_headers(client)
    over = {"file": ("a.wav", b"R" * (1024 * 1024 + 1024), "audio/wav")}
    r = client.post("/api/stt", files=over, data={"language": "en"}, headers=doctor)
    assert r.status_code == 413 and "too long" in r.json()["detail"]
    way_over = {"file": ("a.wav", b"R" * (2 * 1024 * 1024 + 1024), "audio/wav")}
    assert client.post("/api/stt", files=way_over, data={"language": "en"}, headers=doctor).status_code == 413


def test_the_database_pool_size_can_be_set_for_serverless(monkeypatch: pytest.MonkeyPatch) -> None:
    from app import db as database

    saved = database._engine
    try:
        database._engine = None
        monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@db.example.com/d")
        monkeypatch.setenv("DB_POOL_SIZE", "1")
        monkeypatch.setenv("DB_MAX_OVERFLOW", "0")  # zero is allowed: one connection per instance, no more
        get_settings.cache_clear()
        engine = database.get_engine()
        assert (engine.pool.size(), engine.pool._max_overflow) == (1, 0)
    finally:
        database._engine = saved
        get_settings.cache_clear()


def test_setting_up_the_database_once_instead_of_at_every_start(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    from sqlalchemy import inspect

    from app import db as database
    from scripts import init_db

    saved = database._engine
    try:
        database._engine = None
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/fresh.sqlite3")
        monkeypatch.setenv("SKIP_DB_INIT", "1")
        monkeypatch.setenv("DEMO_DOCTOR", "0")
        get_settings.cache_clear()
        with TestClient(create_app()) as skipping:  # startup runs, but must not create anything
            assert skipping.get("/api/health").json()["database"] == "ok"
        assert inspect(database.get_engine()).get_table_names() == []
        init_db.main()  # the once-per-deploy step
        assert {"sessions", "doctors", "rate_events", "email_codes"} <= set(inspect(database.get_engine()).get_table_names())
        init_db.main()  # and it can be run again
    finally:
        database._engine = saved
        get_settings.cache_clear()
