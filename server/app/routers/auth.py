"""Doctor sign-up (with an emailed code), sign-in, profile and sign-out.

Sign-up is three calls: /signup/start (details; we email a 6-digit code), /signup/verify (the code; the account
is created and signed in), /signup/resend (a new code). The old one-step /signup answers 410.
Errors are {"detail": "..."}; code errors may add attempts_left, rate-limit errors add retry_after.
"""
from __future__ import annotations

import json
import secrets
import uuid
from datetime import timedelta
from functools import lru_cache

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session as DbSession, select

from .. import email_codes as ec
from .. import ratelimit as rl
from ..auth import (
    DEMO_DOCTOR_EMAIL,
    DEMO_DOCTOR_PASSWORD,
    current_doctor,
    ensure_demo_doctor,
    hash_password,
    hash_token,
    issue_token,
    verify_password,
)
from ..config import doctor_signup_allowed, get_settings
from ..db import get_session
from ..models import AuthToken, Doctor, EmailCode
from ..schemas import (
    AuthResponse,
    DoctorLoginRequest,
    DoctorOut,
    HealthResponse,
    SignupResendRequest,
    SignupResendResponse,
    SignupStartRequest,
    SignupStartResponse,
    SignupVerifyRequest,
)

router = APIRouter()

PURPOSE = "signup"
WRONG_CODE = "That code is not right. Check the email and try again."


def doctor_out(d: Doctor) -> DoctorOut:
    return DoctorOut(
        id=d.id or 0,
        name=d.name,
        email=d.email,
        specialty=d.specialty,
        clinic=d.clinic,
        reg_no=d.reg_no,
    )


def _problem(status: int, detail: str, **extra: object) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": detail, **extra})


def _require_email_ready() -> None:
    if get_settings().is_production and not get_settings().email_enabled:
        raise HTTPException(status_code=503, detail="Sign-up is not available yet. Email is not set up.")


def _client_ip(request: Request) -> str:
    # See ratelimit.client_ip: the connection's address, or the header named in CLIENT_IP_HEADER behind a proxy.
    return rl.client_ip(request)


def _ip_allows_a_call(db: DbSession, request: Request) -> int | None:
    """Sign-up start and resend calls: 20 an hour per address, counted in the database so it holds across restarts
    and instances. Returns None if this call may go ahead (and counts it), else seconds to wait."""
    key = rl.hashed(_client_ip(request))
    wait = rl.retry_after(db, "signup-ip", key, ec.MAX_CALLS_PER_IP_PER_HOUR, rl.HOUR)
    if wait is None:
        rl.record(db, "signup-ip", key)
    return wait


def _too_many(detail: str, retry_after: int) -> JSONResponse:
    return _problem(429, detail, retry_after=retry_after)


@router.post("/auth/doctor/signup", include_in_schema=False)
def signup_gone() -> None:
    raise HTTPException(status_code=410, detail="Sign-up now needs an email code. Update the app.")


@router.post("/auth/doctor/signup/start", response_model=SignupStartResponse, status_code=202)
async def signup_start(
    body: SignupStartRequest, request: Request, db: DbSession = Depends(get_session)
) -> SignupStartResponse | JSONResponse:
    _require_email_ready()
    name = body.name.strip()
    if not 2 <= len(name) <= 80:
        raise HTTPException(status_code=422, detail="Name must be 2 to 80 characters.")
    email = ec.normalise_email(body.email)

    ip = _client_ip(request)
    wait = _ip_allows_a_call(db, request)
    if wait is None:
        wait = ec.email_limit_retry_after(db, email)
    if wait is not None:
        return _too_many("Too many codes for this email. Try again later.", wait)

    ec.delete_old_codes(db)

    existing = db.exec(select(Doctor).where(Doctor.email == email)).first() is not None
    # Only approved addresses may create a doctor account (DOCTOR_ALLOWED_EMAILS). Everyone else gets the same
    # answer as everyone else, but no email: a challenge that can never succeed, like an existing account's.
    approved = doctor_signup_allowed(email)
    # Hash the password in both cases so the two answers take about the same time.
    password_hash = hash_password(body.password)
    if not name.lower().startswith("dr"):
        name = f"Dr. {name}"
    payload = {} if (existing or not approved) else {
        "name": name,
        "specialty": body.specialty.strip() or "General Physician",
        "clinic": body.clinic.strip(),
        "reg_no": body.reg_no.strip(),
        "password_hash": password_hash,
    }

    challenge_id = str(uuid.uuid4())
    code = ec.make_code()
    sent_at = ec.now()
    row = EmailCode(
        id=challenge_id,
        purpose=PURPOSE,
        email=email,
        code_hash=ec.hash_code(challenge_id, code),
        payload_json=json.dumps(payload),
        existing_account=existing or not approved,
        attempts=0,
        send_count=1,
        last_sent_at=sent_at,
        expires_at=sent_at + ec.CODE_LIFETIME,
        ip=ip,
        created_at=sent_at,
    )
    db.add(row)
    db.commit()
    if existing or approved:
        try:
            await ec.send_code_email(email, code, existing)
        except ec.EmailSendError:
            db.delete(row)
            db.commit()
            return _problem(502, "We couldn't send the email. Check the address and try again in a minute.")

    # The same answer whether or not the address already has an account.
    return SignupStartResponse(
        challenge_id=challenge_id,
        email_masked=ec.mask_email(email),
        expires_in=int(ec.CODE_LIFETIME.total_seconds()),
        resend_in=ec.RESEND_AFTER,
    )


@router.post("/auth/doctor/signup/verify", response_model=AuthResponse, status_code=201)
def signup_verify(body: SignupVerifyRequest, db: DbSession = Depends(get_session)) -> AuthResponse | JSONResponse:
    _require_email_ready()
    code = "".join(body.code.split())
    row = db.get(EmailCode, body.challenge_id)
    if not row or row.purpose != PURPOSE or row.consumed_at is not None or row.existing_account:
        return _problem(400, WRONG_CODE)
    if ec.aware(row.expires_at) <= ec.now():
        return _problem(410, "This code has expired. Send a new one.")
    if row.attempts >= ec.MAX_WRONG_GUESSES:
        return _problem(429, "Too many wrong codes. Send a new one.")
    if len(code) != 6 or not code.isdigit() or not ec.code_matches(row.id, code, row.code_hash):
        row.attempts += 1
        db.add(row)
        db.commit()
        return _problem(400, WRONG_CODE, attempts_left=max(0, ec.MAX_WRONG_GUESSES - row.attempts))

    # Right code: use it up and create the doctor in one transaction. (Checked again here in case the list changed.)
    if not doctor_signup_allowed(row.email):
        return _problem(400, WRONG_CODE)
    taken = _problem(409, "This email already has an account. Sign in instead.")
    if db.exec(select(Doctor).where(Doctor.email == row.email)).first():
        row.consumed_at = ec.now()
        db.add(row)
        db.commit()
        return taken
    data = json.loads(row.payload_json)
    doctor = Doctor(
        name=data["name"],
        email=row.email,
        password_hash=data["password_hash"],
        specialty=data.get("specialty", "General Physician"),
        clinic=data.get("clinic", ""),
        reg_no=data.get("reg_no", ""),
    )
    row.consumed_at = ec.now()
    db.add(row)
    db.add(doctor)
    try:
        db.commit()
    except IntegrityError:  # someone signed up with this email between the check and the commit
        db.rollback()
        return taken
    db.refresh(doctor)
    return AuthResponse(token=issue_token(db, doctor), doctor=doctor_out(doctor))


@router.post("/auth/doctor/signup/resend", response_model=SignupResendResponse, status_code=202)
async def signup_resend(
    body: SignupResendRequest, request: Request, db: DbSession = Depends(get_session)
) -> SignupResendResponse | JSONResponse:
    _require_email_ready()
    row = db.get(EmailCode, body.challenge_id)
    if not row or row.purpose != PURPOSE or row.consumed_at is not None:
        return _problem(400, "That sign-up was not found. Start again.")

    wait = _ip_allows_a_call(db, request)
    if wait is not None:
        return _too_many("Too many codes requested. Try again later.", wait)

    since = int((ec.now() - ec.aware(row.last_sent_at)).total_seconds())
    if since < ec.RESEND_AFTER:
        return _too_many("Wait a moment before asking for another code.", ec.RESEND_AFTER - since)
    if row.send_count >= ec.MAX_SENDS_PER_CHALLENGE:
        left = int((ec.aware(row.created_at) + ec.WINDOW - ec.now()).total_seconds())
        return _too_many("Too many codes sent for this sign-up. Start again later.", max(60, left))
    wait = ec.email_limit_retry_after(db, row.email)
    if wait is not None:
        return _too_many("Too many codes for this email. Try again later.", wait)

    code = ec.make_code()
    # An "existing account" challenge is either a real doctor (email them the sign-in note) or an address that is not
    # approved (email nobody). The answer to the caller is the same either way.
    sends_email = not row.existing_account or db.exec(select(Doctor).where(Doctor.email == row.email)).first() is not None
    if sends_email:
        try:
            await ec.send_code_email(row.email, code, row.existing_account)
        except ec.EmailSendError:
            return _problem(502, "We couldn't send the email. Check the address and try again in a minute.")
    sent_at = ec.now()
    row.code_hash = ec.hash_code(row.id, code)
    row.attempts = 0
    row.expires_at = sent_at + ec.CODE_LIFETIME
    row.last_sent_at = sent_at
    row.send_count += 1
    db.add(row)
    db.commit()
    return SignupResendResponse(expires_in=int(ec.CODE_LIFETIME.total_seconds()), resend_in=ec.RESEND_AFTER)


# Wrong sign-ins are counted three ways over 15 minutes. The first stops guessing one account from one place without
# locking the real doctor out from theirs; the second stops one place trying many accounts; the third is a
# high ceiling for a guess spread across many places.
LOGIN_WINDOW = timedelta(minutes=15)


@lru_cache
def _unknown_account_hash() -> str:
    """A real password hash that nobody's password matches, checked when the address is not an account."""
    return hash_password(secrets.token_urlsafe(16))
LOGIN_LIMITS = (("login-pair", 10), ("login-ip", 30), ("login-email", 50))


def _login_keys(email: str, ip: str) -> dict[str, str]:
    return {"login-pair": rl.hashed(email, ip), "login-ip": rl.hashed(ip), "login-email": rl.hashed(email)}


@router.post("/auth/doctor/login", response_model=AuthResponse)
def login(body: DoctorLoginRequest, request: Request, db: DbSession = Depends(get_session)) -> AuthResponse | JSONResponse:
    email = body.email.strip().lower()
    keys = _login_keys(email, rl.client_ip(request))
    waits = [w for bucket, limit in LOGIN_LIMITS if (w := rl.retry_after(db, bucket, keys[bucket], limit, LOGIN_WINDOW))]
    if waits:
        wait = max(waits)
        return _too_many(f"Too many wrong sign-in attempts. Try again in {max(1, round(wait / 60))} minutes.", wait)
    if email == DEMO_DOCTOR_EMAIL and get_settings().demo_doctor:
        ensure_demo_doctor(db)
    doctor = db.exec(select(Doctor).where(Doctor.email == email)).first()
    # An unknown address must take as long as a known one, or the time it takes to answer says which accounts exist.
    password_ok = verify_password(body.password, doctor.password_hash if doctor else _unknown_account_hash())
    if not doctor or not password_ok:
        for bucket, _limit in LOGIN_LIMITS:
            rl.record(db, bucket, keys[bucket])
        raise HTTPException(status_code=401, detail="Email or password is wrong.")
    rl.clear(db, "login-pair", keys["login-pair"])  # a right password wipes this doctor's own count
    return AuthResponse(token=issue_token(db, doctor), doctor=doctor_out(doctor))


@router.get("/auth/doctor/demo")
def demo_credentials() -> dict[str, str | bool]:
    """Lets the login screen offer a one-click demo account."""
    enabled = get_settings().demo_doctor
    return {
        "enabled": enabled,
        "email": DEMO_DOCTOR_EMAIL if enabled else "",
        "password": DEMO_DOCTOR_PASSWORD if enabled else "",
    }


@router.get("/auth/doctor/me", response_model=DoctorOut)
def me(doctor: Doctor = Depends(current_doctor)) -> DoctorOut:
    return doctor_out(doctor)


@router.post("/auth/doctor/logout", response_model=HealthResponse)
def logout(
    authorization: str | None = Header(default=None),
    db: DbSession = Depends(get_session),
) -> HealthResponse:
    if authorization:
        token = authorization.partition(" ")[2].strip()
        row = db.get(AuthToken, hash_token(token))
        if row:
            db.delete(row)
            db.commit()
    return HealthResponse(ok=True)
