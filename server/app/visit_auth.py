"""Who may touch a patient's visit.

A visit used to be identified only by its number (1, 2, 3...), so anyone could read or change anyone's. Now the
kiosk that creates a visit receives a random secret once (`visit_token`) and sends it with every call
(`X-Visit-Token`). The database keeps only its SHA-256. A wrong, missing or other visit's secret answers 404, the
same as a visit that does not exist, so nothing confirms which numbers are real.

A signed-in doctor can also reach any visit (that is the doctor's job), through the /doctor routes and the
prescription link below.

The prescription PDF is a plain download link, which cannot carry a header. So a caller first asks for a link
(visit secret or doctor sign-in) and gets a URL signed for that visit, valid for 5 minutes.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time

from fastapi import Depends, Header, HTTPException, Request
from sqlmodel import Session as DbSession

from .auth import current_doctor
from .config import secret_key
from .db import get_session
from .models import Session as PatientSession

LINK_LIFETIME = 300  # seconds


def new_visit_token() -> str:
    return secrets.token_urlsafe(24)


def hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def visit_matches(visit: PatientSession | None, token: str | None) -> bool:
    """Is `token` the secret of this visit? Visits from before secrets existed (empty hash) never match."""
    if visit is None or not token or not visit.visit_token_hash:
        return False
    return hmac.compare_digest(hash_secret(token), visit.visit_token_hash)


def _not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Session not found")


def patient_visit(
    session_id: int,
    x_visit_token: str | None = Header(default=None),
    db: DbSession = Depends(get_session),
) -> PatientSession:
    """The visit named in the URL, if the caller holds its secret. For every patient-side call."""
    visit = db.get(PatientSession, session_id)
    if not visit_matches(visit, x_visit_token):
        raise _not_found()
    return visit  # type: ignore[return-value]


def visit_or_doctor(
    session_id: int,
    x_visit_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
    db: DbSession = Depends(get_session),
) -> PatientSession:
    """The visit named in the URL, for its own kiosk or for a signed-in doctor."""
    visit = db.get(PatientSession, session_id)
    if visit_matches(visit, x_visit_token):
        return visit  # type: ignore[return-value]
    if authorization:
        try:
            current_doctor(authorization=authorization, db=db)
        except HTTPException:
            raise _not_found() from None
        if visit is not None:
            return visit
    raise _not_found()


def speech_caller(
    x_visit_id: int | None = Header(default=None),
    x_visit_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
    db: DbSession = Depends(get_session),
) -> str:
    """/api/stt and /api/tts spend Sarvam credits. Returns who is calling, which the limits are counted against:
    "visit:7" (a kiosk with a real visit), "doctor:2", or "anon" (no credentials at all).

    "anon" exists because the kiosk speaks twice before a visit exists: the Listen button and the microphone beside the
    name field on the details screen (the visit is only created when Next is tapped). Strangers get a small per-address
    allowance for short requests only (see routers/speech.py); everything bigger needs a visit or a doctor.
    Credentials that are presented but wrong are refused, not treated as anonymous."""
    if x_visit_id is not None and visit_matches(db.get(PatientSession, x_visit_id), x_visit_token):
        return f"visit:{x_visit_id}"
    if authorization:
        doctor = current_doctor(authorization=authorization, db=db)  # 401 if it is not a valid sign-in
        return f"doctor:{doctor.id}"
    if x_visit_id is not None or x_visit_token:
        raise HTTPException(status_code=401, detail="That visit is not valid. Start again.")
    return "anon"


# ── Signed prescription links ─────────────────────────────────────────────────

def _sign(session_id: int, exp: int) -> str:
    return hmac.new(secret_key(), f"pdf:{session_id}:{exp}".encode(), hashlib.sha256).hexdigest()


def sign_pdf_link(session_id: int) -> tuple[int, str]:
    exp = int(time.time()) + LINK_LIFETIME
    return exp, _sign(session_id, exp)


def check_pdf_link(session_id: int, exp: int, sig: str) -> str:
    """"ok", "expired" or "bad". The signature covers the visit number, so a link opens only its own PDF."""
    if not hmac.compare_digest(_sign(session_id, exp), sig):
        return "bad"
    return "ok" if exp >= int(time.time()) else "expired"
