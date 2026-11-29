"""Doctor accounts: password hashing, bearer tokens, and the FastAPI dependency.

Standard library only (PBKDF2-SHA256), so the repo still starts with no keys.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, HTTPException
from sqlmodel import Session as DbSession, col, select

from .db import get_session
from .models import AuthToken, Doctor

TOKEN_LIFETIME = timedelta(hours=24)

_ITERATIONS = 200_000

DEMO_DOCTOR_EMAIL = "demo@lakshansetu.in"
DEMO_DOCTOR_PASSWORD = "demo1234"


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _algo, iters, salt, digest = stored.split("$")
        check = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(check.hex(), digest)
    except (ValueError, TypeError):
        return False


def hash_token(token: str) -> str:
    """What the database stores in place of a sign-in token."""
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(db: DbSession, doctor: Doctor) -> str:
    """A new sign-in token, good for 24 hours. The caller gets it once; only its hash is stored."""
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    db.add(AuthToken(token=hash_token(token), doctor_id=doctor.id or 0, created_at=now, expires_at=now + TOKEN_LIFETIME))
    db.commit()
    return token


def purge_stale_tokens(db: DbSession) -> int:
    """Delete expired tokens, and tokens from older builds (stored in plain text, with no expiry): those doctors
    sign in once more. Returns how many were removed."""
    now = datetime.now(timezone.utc)
    stale = db.exec(
        select(AuthToken).where((col(AuthToken.expires_at).is_(None)) | (col(AuthToken.expires_at) < now))
    ).all()
    for row in stale:
        db.delete(row)
    db.commit()
    return len(stale)


def _token_from_header(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() != "bearer" or not value.strip():
        return None
    return value.strip()


def current_doctor(
    authorization: str | None = Header(default=None),
    db: DbSession = Depends(get_session),
) -> Doctor:
    token = _token_from_header(authorization)
    if not token:
        raise HTTPException(status_code=401, detail="Sign in as a doctor first")
    row = db.get(AuthToken, hash_token(token))
    if row is not None and (
        row.expires_at is None
        or (row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc))
        <= datetime.now(timezone.utc)
    ):
        db.delete(row)
        db.commit()
        row = None
    doctor = db.get(Doctor, row.doctor_id) if row else None
    if not doctor:
        raise HTTPException(status_code=401, detail="Your sign-in has expired. Sign in again.")
    return doctor


def ensure_demo_doctor(db: DbSession) -> None:
    exists = db.exec(select(Doctor).where(Doctor.email == DEMO_DOCTOR_EMAIL)).first()
    if exists:
        return
    db.add(
        Doctor(
            name="Dr. Meera Sharma",
            email=DEMO_DOCTOR_EMAIL,
            password_hash=hash_password(DEMO_DOCTOR_PASSWORD),
            specialty="General Physician (demo account)",
            clinic="Community Health Centre, Rohtak",
            reg_no="DEMO-0001",
        )
    )
    db.commit()
