"""
Pydantic v2 request/response schemas — mirrors web/src/lib/types.ts.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── Config ────────────────────────────────────────────────────────────────────

class ConfigResponse(BaseModel):
    voice: bool        # a Sarvam key is set: speech and translation work
    lexicon_size: int
    translate: bool = False   # doctor free text can be written in English and translated
    email: bool = False       # SMTP is set up: sign-up codes are emailed
    dev_email_log: bool = False  # no SMTP and not production: codes are printed in the server log instead


class HealthResponse(BaseModel):
    ok: bool = True


class HealthStatus(BaseModel):
    """GET /api/health: is the server up, and does the database answer. No details on purpose."""

    ok: bool = True
    database: str = "ok"  # "ok" or "error"


# ── Sessions ──────────────────────────────────────────────────────────────────

class CreateSessionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    age: int = Field(ge=0, le=120)
    sex: Optional[str] = Field(default=None, pattern="^(M|F|O)$")
    language: str = Field(default="hi", pattern="^(hi|hr|pa|mr)$")


class CreateSessionResponse(BaseModel):
    id: int
    token_no: int
    language: str = "hi"
    # The secret for this visit, shown once. The kiosk sends it with every call; the server keeps only its hash.
    visit_token: str


class PrescriptionLink(BaseModel):
    """A short-lived signed address for the prescription PDF."""

    url: str
    expires_in: int


# Limits on what a stranger can send: a patient's sentence is a few hundred characters; these leave plenty of room.
class UtteranceRequest(BaseModel):
    text: str = Field(max_length=2000)  # a recording can run 29 seconds: roughly 600 characters; this leaves room
    source: str = Field(default="typed", max_length=16)   # sarvam | typed
    english_gist: Optional[str] = Field(default=None, max_length=4000)


class FinishRequest(BaseModel):
    """What the patient said since the last "send to doctor", kept on the kiosk until the button was pressed."""
    lines: list[UtteranceRequest] = Field(default_factory=list, max_length=50)


class FinishResponse(BaseModel):
    token_no: int
    say: str


# ── Pipeline turn result ──────────────────────────────────────────────────────

class MatchResult(BaseModel):
    phrase_id: str
    patient_words: str
    span: list[int]
    label_en: str
    ambiguous: bool
    negated: bool = False
    may_mean: list[str] = []
    verified: bool


class TurnResult(BaseModel):
    matches: list[MatchResult] = []
    medicine_request: bool = False
    say: str = ""
    finished: bool = False   # the patient said they are done, so the visit was sent to the doctor


# ── Doctor accounts ───────────────────────────────────────────────────────────

class SignupStartRequest(BaseModel):
    """Step 1 of doctor sign-up: the details. Nothing is created until the emailed code is entered."""

    name: str = Field(max_length=80)
    email: str = Field(min_length=5, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
    specialty: str = Field(default="", max_length=120)
    clinic: str = Field(default="", max_length=200)
    reg_no: str = Field(default="", max_length=60)


class SignupStartResponse(BaseModel):
    challenge_id: str
    email_masked: str
    expires_in: int
    resend_in: int


class SignupVerifyRequest(BaseModel):
    challenge_id: str = Field(max_length=64)
    code: str = Field(max_length=32)


class SignupResendRequest(BaseModel):
    challenge_id: str = Field(max_length=64)


class SignupResendResponse(BaseModel):
    expires_in: int
    resend_in: int


class DoctorLoginRequest(BaseModel):
    email: str
    password: str


class DoctorOut(BaseModel):
    id: int
    name: str
    email: str
    specialty: str
    clinic: str
    reg_no: str


class AuthResponse(BaseModel):
    token: str
    doctor: DoctorOut


# ── Consult questions (doctor -> patient) ─────────────────────────────────────

class QuestionOption(BaseModel):
    code: str
    label_hi: str
    label_pa: str = ""
    label_mr: str = ""
    label_en: str = ""
    icon: str = ""


class QuestionTemplate(BaseModel):
    id: str
    group: str
    en: str
    hi: str
    pa: str = ""
    mr: str = ""
    kind: str
    options: list[QuestionOption] = []


class AskQuestionRequest(BaseModel):
    template_id: Optional[str] = Field(default=None, max_length=64)
    text_en: Optional[str] = Field(default=None, max_length=500)
    text_hi: Optional[str] = Field(default=None, max_length=500)


class ConsultQuestionOut(BaseModel):
    id: int
    text_en: str
    text_hi: str
    text_pa: str = ""
    text_mr: str = ""
    kind: str
    options: list[QuestionOption]
    answer_text: Optional[str]
    answer_code: Optional[str]
    answer_en: Optional[str]
    asked_at: datetime
    answered_at: Optional[datetime]


class AnswerQuestionRequest(BaseModel):
    text: Optional[str] = Field(default=None, max_length=2000)
    code: Optional[str] = Field(default=None, max_length=64)
    source: str = Field(default="typed", max_length=16)   # sarvam | typed


# ── Doctor ────────────────────────────────────────────────────────────────────

class QueueEntry(BaseModel):
    id: int
    token_no: int
    name: Optional[str]
    age: Optional[int]
    sex: Optional[str]
    language: str = "hi"
    status: str = "waiting"
    chief_complaint_en: str
    symptoms_en: list[str] = []
    waiting_min: int
    submitted_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    doctor_name: Optional[str] = None
    awaiting_answer: bool = False
    closed_at: Optional[datetime] = None


class DoctorStats(BaseModel):
    speaking: int
    waiting: int
    in_consult: int
    done_today: int


class FindingOut(BaseModel):
    id: int
    label_en: str
    patient_words: str
    duration: Optional[str]
    pattern: Optional[str]
    severity: Optional[str] = None
    ambiguous: bool = False
    negated: bool = False
    may_mean: list[str] = []   # what an unclear word could also mean; for the doctor only
    verified: bool


class TranscriptEntry(BaseModel):
    at: datetime  # UTC; the screen shows it in local time
    text: str
    source: str
    english_gist: Optional[str] = None


class History(BaseModel):
    session: dict[str, Any]
    chief_complaint_en: str
    findings: list[FindingOut]
    asked_for_medicine: bool
    transcript: list[TranscriptEntry]
    questions: list[ConsultQuestionOut] = []
    prescription: Optional["PrescriptionOut"] = None


class PatchFinding(BaseModel):
    label_en: Optional[str] = Field(default=None, max_length=200)
    duration: Optional[str] = Field(default=None, max_length=60)
    status: Optional[str] = Field(default=None, max_length=20)


# ── Speech (needs a Sarvam key) ───────────────────────────────────────────────

class STTResponse(BaseModel):
    text: str
    english_gist: str


class TTSRequest(BaseModel):
    text: str = Field(max_length=2500)  # a whole prescription read aloud is the longest thing the kiosk speaks
    lang: str = Field(default="hi", pattern="^(hi|hr|pa|mr)$")


# ── Prescription / Explain-back (P1) ─────────────────────────────────────────

class RxItemSchema(BaseModel):
    medicine: str = Field(max_length=120)
    strength: str = Field(default="", max_length=60)
    dose_count: str = Field(default="1", max_length=20)
    form: str = Field(default="tablet", max_length=30)
    frequency: str = Field(default="", max_length=30)
    timing: str = Field(default="", max_length=30)
    duration_days: Optional[int] = None
    duration_weeks: Optional[int] = None


class AdviceItem(BaseModel):
    code: str
    en: str
    hi: str
    pa: str = ""
    mr: str = ""


class RxApproveRequest(BaseModel):
    items: list[RxItemSchema] = Field(max_length=30)
    explanation_hi: str = Field(default="", max_length=4000)
    explanation_pa: str = Field(default="", max_length=4000)
    explanation_mr: str = Field(default="", max_length=4000)
    advice_codes: list[str] = Field(default=[], max_length=30)
    custom_advice_en: Optional[str] = Field(default=None, max_length=500)
    follow_up_days: Optional[int] = Field(default=None, ge=1, le=365)
    notes_en: str = Field(default="", max_length=1000)


class RxPreviewRequest(BaseModel):
    items: list[RxItemSchema] = Field(max_length=30)


class RxLineOut(BaseModel):
    medicine: str
    strength: str
    form: str
    dose_count: str
    frequency: str
    timing: str
    timing_hi: str
    timing_pa: str = ""
    timing_mr: str = ""
    duration_en: str
    duration_hi: str
    duration_pa: str = ""
    duration_mr: str = ""
    slots: dict[str, bool]
    explain_hi: str
    explain_pa: str = ""
    explain_mr: str = ""


class PrescriptionOut(BaseModel):
    items: list[RxLineOut]
    advice: list[AdviceItem]
    follow_up_days: Optional[int]
    follow_up_hi: str
    follow_up_pa: str = ""
    follow_up_mr: str = ""
    notes_en: str
    explanation_hi: str
    explanation_pa: str = ""
    explanation_mr: str = ""
    approved_at: Optional[datetime]
    doctor: Optional[DoctorOut] = None


# ── Patient's live view of their visit ────────────────────────────────────────

class PatientState(BaseModel):
    id: int
    token_no: int
    name: Optional[str]
    age: Optional[int]
    sex: Optional[str]
    language: str = "hi"
    status: str
    queue_ahead: int
    doctor: Optional[DoctorOut] = None
    question: Optional[ConsultQuestionOut] = None
    prescription: Optional[PrescriptionOut] = None
    symptoms: list[dict[str, str]] = []


class RxApproveResponse(BaseModel):
    approved_at: datetime


class RxPollResponse(BaseModel):
    explanation_hi: str
    approved_at: datetime
History.model_rebuild()
