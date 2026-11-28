"""
SQLModel database models.

Session status lifecycle (patient visit):
  intake      patient is speaking at the kiosk
  follow_up   the app asked its own clarifying question (lexicon follow-up)
  waiting     patient pressed "send to doctor"; in the doctor's queue
  in_consult  a doctor opened the visit
  done        doctor sent the prescription to the patient
  seen        doctor closed the visit without a prescription
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


ACTIVE_STATUSES = ("intake", "follow_up", "waiting", "in_consult")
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
    triage: str = "green"   # green | amber | red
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
    source: str = "browser"  # browser | sarvam | typed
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
    status: str = "confirmed"  # confirmed | needs_follow_up | resolved
    verified: bool = False


class FollowUp(SQLModel, table=True):
    __tablename__ = "follow_ups"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id")
    finding_id: int = Field(foreign_key="findings.id")
    question_hi: str
    options_json: str  # JSON string
    answer_text: Optional[str] = None
    answer_code: Optional[str] = None
    asked_at: datetime = Field(default_factory=_utcnow)
    answered_at: Optional[datetime] = None


class DoctorQuestion(SQLModel, table=True):
    """A question the doctor sends to the patient's screen during the consult."""

    __tablename__ = "doctor_questions"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id", index=True)
    doctor_id: Optional[int] = Field(default=None, foreign_key="doctors.id")
    template_id: Optional[str] = None
    text_en: str = ""
    text_hi: str
    kind: str = "free"          # yes_no | choice | free
    options_json: str = "[]"    # [{code, label_hi, label_en, icon}]
    answer_text: Optional[str] = None   # what the patient said / tapped (Hindi)
    answer_code: Optional[str] = None   # option code when tapped or recognised
    answer_en: Optional[str] = None     # English for the doctor
    asked_at: datetime = Field(default_factory=_utcnow)
    answered_at: Optional[datetime] = None


class Alert(SQLModel, table=True):
    __tablename__ = "alerts"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id")
    rule_id: str
    level: str  # red | amber
    alert_en: str
    trigger_words: str = ""
    created_at: datetime = Field(default_factory=_utcnow)


class Prescription(SQLModel, table=True):
    __tablename__ = "prescriptions"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="sessions.id")
    dictation_en: str = ""
    items_json: str = "[]"
    explanation_hi: str = ""
    advice_json: str = "[]"      # [{code, en, hi}]
    follow_up_days: Optional[int] = None
    notes_en: str = ""
    doctor_id: Optional[int] = Field(default=None, foreign_key="doctors.id")
    approved_at: Optional[datetime] = None
