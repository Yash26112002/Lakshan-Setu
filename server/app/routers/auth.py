"""Doctor sign-up, sign-in, profile and sign-out."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlmodel import Session as DbSession, select

from ..auth import (
    DEMO_DOCTOR_EMAIL,
    DEMO_DOCTOR_PASSWORD,
    current_doctor,
    ensure_demo_doctor,
    hash_password,
    issue_token,
    verify_password,
)
from ..config import get_settings
from ..db import get_session
from ..models import AuthToken, Doctor
from ..schemas import (
    AuthResponse,
    DoctorLoginRequest,
    DoctorOut,
    DoctorSignupRequest,
    HealthResponse,
)

router = APIRouter()


def doctor_out(d: Doctor) -> DoctorOut:
    return DoctorOut(
        id=d.id or 0,
        name=d.name,
        email=d.email,
        specialty=d.specialty,
        clinic=d.clinic,
        reg_no=d.reg_no,
    )


@router.post("/auth/doctor/signup", response_model=AuthResponse, status_code=201)
def signup(body: DoctorSignupRequest, db: DbSession = Depends(get_session)) -> AuthResponse:
    email = body.email.strip().lower()
    if db.exec(select(Doctor).where(Doctor.email == email)).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.")
    name = body.name.strip()
    if not name.lower().startswith("dr"):
        name = f"Dr. {name}"
    doctor = Doctor(
        name=name,
        email=email,
        password_hash=hash_password(body.password),
        specialty=body.specialty.strip() or "General Physician",
        clinic=body.clinic.strip(),
        reg_no=body.reg_no.strip(),
    )
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return AuthResponse(token=issue_token(db, doctor), doctor=doctor_out(doctor))


@router.post("/auth/doctor/login", response_model=AuthResponse)
def login(body: DoctorLoginRequest, db: DbSession = Depends(get_session)) -> AuthResponse:
    email = body.email.strip().lower()
    if email == DEMO_DOCTOR_EMAIL and get_settings().demo_doctor:
        ensure_demo_doctor(db)
    doctor = db.exec(select(Doctor).where(Doctor.email == email)).first()
    if not doctor or not verify_password(body.password, doctor.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is wrong.")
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
        row = db.get(AuthToken, token)
        if row:
            db.delete(row)
            db.commit()
    return HealthResponse(ok=True)
