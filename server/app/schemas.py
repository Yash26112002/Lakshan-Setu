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


class HealthResponse(BaseModel):
    ok: bool = True


# ── Sessions ──────────────────────────────────────────────────────────────────

class CreateSessionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    age: int = Field(ge=0, le=120)
    sex: Optional[str] = Field(default=None, pattern="^(M|F|O)$")
    language: str = Field(default="hi", pattern="^(hi|hr|pa)$")


class CreateSessionResponse(BaseModel):
    id: int
    token_no: int
    language: str = "hi"


class UtteranceRequest(BaseModel):
    text: str
    source: str = "typed"   # sarvam | typed
    english_gist: Optional[str] = None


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

class DoctorSignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=6, max_length=128)
    specialty: str = ""
    clinic: str = ""
    reg_no: str = ""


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
    label_en: str = ""
    icon: str = ""


class QuestionTemplate(BaseModel):
    id: str
    group: str
    en: str
    hi: str
    pa: str = ""
    kind: str
    options: list[QuestionOption] = []


class AskQuestionRequest(BaseModel):
    template_id: Optional[str] = None
    text_en: Optional[str] = None
    text_hi: Optional[str] = None
    kind: str = Field(default="free", pattern="^(yes_no|choice|free)$")


class ConsultQuestionOut(BaseModel):
    id: int
    text_en: str
    text_hi: str
    text_pa: str = ""
    kind: str
    options: list[QuestionOption]
    answer_text: Optional[str]
    answer_code: Optional[str]
    answer_en: Optional[str]
    asked_at: datetime
    answered_at: Optional[datetime]


class AnswerQuestionRequest(BaseModel):
    text: Optional[str] = None
    code: Optional[str] = None
    source: str = "typed"   # sarvam | typed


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
    at: str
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
    label_en: Optional[str] = None
    duration: Optional[str] = None
    status: Optional[str] = None


# ── Speech (needs a Sarvam key) ───────────────────────────────────────────────

class STTResponse(BaseModel):
    text: str
    english_gist: str


class TTSRequest(BaseModel):
    text: str
    lang: str = Field(default="hi", pattern="^(hi|hr|pa)$")


# ── Prescription / Explain-back (P1) ─────────────────────────────────────────

class RxItemSchema(BaseModel):
    medicine: str
    strength: str = ""
    dose_count: str = "1"
    form: str = "tablet"
    frequency: str = ""
    timing: str = ""
    duration_days: Optional[int] = None
    duration_weeks: Optional[int] = None
    parse_error: bool = False
    original_line: str = ""


class RxParseRequest(BaseModel):
    dictation_en: str


class RxParseResponse(BaseModel):
    items: list[RxItemSchema]
    explanation_hi: str
    explanation_pa: str = ""


class AdviceItem(BaseModel):
    code: str
    en: str
    hi: str
    pa: str = ""


class RxApproveRequest(BaseModel):
    items: list[RxItemSchema]
    explanation_hi: str = ""
    explanation_pa: str = ""
    advice_codes: list[str] = []
    custom_advice_en: Optional[str] = None
    follow_up_days: Optional[int] = Field(default=None, ge=1, le=365)
    notes_en: str = ""


class RxPreviewRequest(BaseModel):
    items: list[RxItemSchema]


class RxLineOut(BaseModel):
    medicine: str
    strength: str
    form: str
    dose_count: str
    frequency: str
    timing: str
    timing_hi: str
    timing_pa: str = ""
    duration_en: str
    duration_hi: str
    duration_pa: str = ""
    slots: dict[str, bool]
    explain_hi: str
    explain_pa: str = ""


class PrescriptionOut(BaseModel):
    items: list[RxLineOut]
    advice: list[AdviceItem]
    follow_up_days: Optional[int]
    follow_up_hi: str
    follow_up_pa: str = ""
    notes_en: str
    explanation_hi: str
    explanation_pa: str = ""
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
