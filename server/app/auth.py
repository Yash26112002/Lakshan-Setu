"""Doctor accounts: password hashing, bearer tokens, and the FastAPI dependency.

Standard library only (PBKDF2-SHA256), so the repo still starts with no keys.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets

from fastapi import Depends, Header, HTTPException
from sqlmodel import Session as DbSession, select

from .db import get_session
from .models import AuthToken, Doctor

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


def issue_token(db: DbSession, doctor: Doctor) -> str:
    token = secrets.token_urlsafe(32)
    db.add(AuthToken(token=token, doctor_id=doctor.id or 0))
    db.commit()
    return token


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
    row = db.get(AuthToken, token)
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
