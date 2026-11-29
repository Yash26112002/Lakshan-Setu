"""
SQLModel database models.

Session status lifecycle (patient visit):
  intake      patient is speaking or typing at the kiosk
  waiting     patient pressed "send to doctor"; in the doctor's queue
  in_consult  a doctor opened the visit
  done        doctor sent the prescription to the patient
  seen        doctor closed the visit without a prescription (a visit that is not needed)
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import CHAR, Column, Index, String, Text
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


ACTIVE_STATUSES = ("intake", "waiting", "in_consult")
CLOSED_STATUSES = ("done", "seen")


class Doctor(SQLModel, table=True):
    __tablename__ = "doctors"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str = Field(index=True, unique=True)
    password_hash: str
    specialty: str = "General Physician"
    clinic: str = ""
    reg_no: str = ""
    created_at: datetime = Field(default_factory=_utcnow)


class AuthToken(SQLModel, table=True):
    __tablename__ = "auth_tokens"

    token: str = Field(primary_key=True)
    doctor_id: int = Field(foreign_key="doctors.id", index=True)
    created_at: datetime = Field(default_factory=_utcnow)


class Session(SQLModel, table=True):
    __tablename__ = "sessions"

    id: Optional[int] = Field(default=None, primary_key=True)
    token_no: int
    name: Optional[str] = None
    age: Optional[int] = None
    sex: Optional[str] = None  # M / F / O
    created_at: datetime = Field(default_factory=_utcnow)
    status: str = "intake"
    triage: str = "green"   # legacy column, unused: kept so old SQLite files still insert
    language: str = "hi"    # hi | hr | pa
    asked_for_medicine: bool = False
    doctor_id: Optional[int] = Field(default=None, foreign_key="doctors.id")
    submitted_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None


class Utterance(SQLModel, table=True):
    __tablename__ = "utterances"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id")
    text_original: str
    text_normalised: str = ""
    source: str = "typed"  # sarvam | typed
    english_gist: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)


class Finding(SQLModel, table=True):
    __tablename__ = "findings"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id")
    phrase_id: str
    symptom_code: str
    label_en: str
    patient_words: str
    span_start: int = 0
    span_end: int = 0
    duration: Optional[str] = None
    pattern: Optional[str] = None
    severity: Optional[str] = None
    status: str = "confirmed"  # confirmed | ambiguous | denied (the patient said they do not have it)
    verified: bool = False


class DoctorQuestion(SQLModel, table=True):
    """A question the doctor sends to the patient's screen during the consult."""

    __tablename__ = "doctor_questions"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id", index=True)
    doctor_id: Optional[int] = Field(default=None, foreign_key="doctors.id")
    template_id: Optional[str] = None
    text_en: str = ""
    text_hi: str
    text_pa: str = ""           # filled for Punjabi patients
    text_mr: str = ""           # filled for Marathi patients
    kind: str = "free"          # yes_no | choice | free
    options_json: str = "[]"    # [{code, label_hi, label_en, icon}]
    answer_text: Optional[str] = None   # what the patient said (Hindi, Haryanvi, Punjabi or Marathi)
    answer_code: Optional[str] = None   # option code when tapped or recognised
    answer_en: Optional[str] = None     # English for the doctor
    asked_at: datetime = Field(default_factory=_utcnow)
    answered_at: Optional[datetime] = None


class Prescription(SQLModel, table=True):
    __tablename__ = "prescriptions"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id")
    dictation_en: str = ""      # legacy column, unused: kept so old SQLite files still insert
    items_json: str = "[]"
    explanation_hi: str = ""
    explanation_pa: str = ""
    explanation_mr: str = ""
    advice_json: str = "[]"      # [{code, en, hi, pa}]
    follow_up_days: Optional[int] = None
    notes_en: str = ""
    doctor_id: Optional[int] = Field(default=None, foreign_key="doctors.id")
    approved_at: Optional[datetime] = None


class EmailCode(SQLModel, table=True):
    """A pending doctor sign-up waiting for the 6-digit code that was emailed.

    The code itself is never stored (only an HMAC of it), and neither is the plain password
    (the payload carries a password hash). Times are naive UTC. Lengths are explicit because
    MySQL needs a length on every VARCHAR; PostgreSQL and SQLite do not mind.
    """

    __tablename__ = "email_codes"
    __table_args__ = (Index("ix_email_codes_email_purpose_created", "email", "purpose", "created_at"),)

    id: str = Field(sa_column=Column(String(36), primary_key=True))  # str(uuid4()): the unguessable challenge_id
    purpose: str = Field(sa_column=Column(String(16), nullable=False))  # "signup"; "reset" is kept for later
    email: str = Field(sa_column=Column(String(254), nullable=False, index=True))
    code_hash: str = Field(sa_column=Column(CHAR(64), nullable=False))
    payload_json: str = Field(default="{}", sa_column=Column(Text, nullable=False))
    existing_account: bool = False  # the email already has a doctor: this challenge can never succeed
    attempts: int = 0  # wrong guesses for the current code
    send_count: int = 0  # codes sent for this challenge
    last_sent_at: datetime
    expires_at: datetime
    consumed_at: Optional[datetime] = None
    ip: str = Field(default="", sa_column=Column(String(45), nullable=False))
    created_at: datetime
