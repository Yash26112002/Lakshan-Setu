"""Turn database rows into the response shapes both screens read."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Session as DbSession, col, select

from .models import (
    Doctor,
    DoctorQuestion,
    Finding,
    Prescription,
    Session as PatientSession,
)
from .pipeline.lexicon import may_mean_labels
from .pipeline.rx_explain import dose_slots, duration_text, explain_item, explain_items, follow_up_text, timing_text
from .pipeline.rx_item import RxItem
from .schemas import (
    AdviceItem,
    ConsultQuestionOut,
    DoctorOut,
    FindingOut,
    PatientState,
    PrescriptionOut,
    QuestionOption,
    QueueEntry,
    RxLineOut,
)

_STATUS_ORDER = {"in_consult": 0, "waiting": 1, "intake": 2}


def as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def waiting_minutes(since: datetime) -> int:
    delta = datetime.now(timezone.utc) - as_utc(since)
    return max(0, int(delta.total_seconds() // 60))


def doctor_out(d: Optional[Doctor]) -> Optional[DoctorOut]:
    if d is None:
        return None
    return DoctorOut(
        id=d.id or 0, name=d.name, email=d.email,
        specialty=d.specialty, clinic=d.clinic, reg_no=d.reg_no,
    )


def question_out(q: DoctorQuestion) -> ConsultQuestionOut:
    return ConsultQuestionOut(
        id=q.id or 0,
        text_en=q.text_en,
        text_hi=q.text_hi,
        text_pa=q.text_pa,
        text_mr=q.text_mr,
        kind=q.kind,
        options=[QuestionOption(**o) for o in json.loads(q.options_json or "[]")],
        answer_text=q.answer_text,
        answer_code=q.answer_code,
        answer_en=q.answer_en,
        asked_at=as_utc(q.asked_at),
        answered_at=as_utc(q.answered_at) if q.answered_at else None,
    )


def rx_line(item: RxItem) -> RxLineOut:
    return RxLineOut(
        medicine=item.medicine,
        strength=item.strength,
        form=item.form,
        dose_count=item.dose_count,
        frequency=item.frequency,
        timing=item.timing,
        timing_hi=timing_text(item.timing, "hi"),
        timing_pa=timing_text(item.timing, "pa"),
        timing_mr=timing_text(item.timing, "mr"),
        duration_en=duration_text(item, "en"),
        duration_hi=duration_text(item, "hi"),
        duration_pa=duration_text(item, "pa"),
        duration_mr=duration_text(item, "mr"),
        slots=dose_slots(item.frequency),
        explain_hi=explain_item(item, "hi"),
        explain_pa=explain_item(item, "pa"),
        explain_mr=explain_item(item, "mr"),
    )


def prescription_out(db: DbSession, rx: Prescription) -> PrescriptionOut:
    raw_items = json.loads(rx.items_json or "[]")
    items: list[RxItem] = []
    for raw in raw_items:
        fields = {k: v for k, v in raw.items() if k in RxItem.__dataclass_fields__}
        items.append(RxItem(**fields))
    return PrescriptionOut(
        items=[rx_line(i) for i in items],
        advice=[AdviceItem(**a) for a in json.loads(rx.advice_json or "[]")],
        follow_up_days=rx.follow_up_days,
        follow_up_hi=follow_up_text(rx.follow_up_days, "hi"),
        follow_up_pa=follow_up_text(rx.follow_up_days, "pa"),
        follow_up_mr=follow_up_text(rx.follow_up_days, "mr"),
        notes_en=rx.notes_en or "",
        explanation_hi=rx.explanation_hi,
        explanation_pa=rx.explanation_pa or explain_items(items, "pa"),
        explanation_mr=rx.explanation_mr or explain_items(items, "mr"),
        approved_at=as_utc(rx.approved_at) if rx.approved_at else None,
        doctor=doctor_out(db.get(Doctor, rx.doctor_id) if rx.doctor_id else None),
    )


def approved_prescription(db: DbSession, session_id: int) -> Optional[Prescription]:
    rx = db.exec(select(Prescription).where(Prescription.session_id == session_id)).first()
    return rx if rx and rx.approved_at else None


def open_question(db: DbSession, session_id: int) -> Optional[DoctorQuestion]:
    return db.exec(
        select(DoctorQuestion)
        .where(DoctorQuestion.session_id == session_id, col(DoctorQuestion.answered_at).is_(None))
        .order_by(col(DoctorQuestion.id).desc())
    ).first()


def present(findings: list[Finding]) -> list[Finding]:
    """Symptoms the patient has. Denied ones ("no fever") are shown apart, never as symptoms."""
    return [f for f in findings if f.status != "denied"]


def finding_out(f: Finding) -> FindingOut:
    return FindingOut(
        id=f.id or 0,
        label_en=f.label_en,
        patient_words=f.patient_words,
        duration=f.duration,
        pattern=f.pattern,
        severity=f.severity,
        ambiguous=f.status == "ambiguous",
        negated=f.status == "denied",
        may_mean=may_mean_labels(f.symptom_code) if f.status == "ambiguous" else [],
        verified=f.verified,
    )


def chief_complaint(findings: list[Finding]) -> str:
    findings = present(findings)
    if not findings:
        return "No symptoms recorded yet"
    # The first thing the patient said: findings are saved in the order they were spoken
    # (utterance by utterance, left to right within one), so the lowest id is the earliest.
    primary = min(findings, key=lambda f: f.id or 0)
    text = primary.label_en.rstrip("?")
    if primary.duration:
        text = f"{text}, {primary.duration}"
    return text


def queue_entry(db: DbSession, ps: PatientSession) -> QueueEntry:
    assert ps.id is not None
    findings = list(db.exec(select(Finding).where(Finding.session_id == ps.id).order_by(Finding.id)))
    labels: list[str] = []
    for f in present(findings):
        label = f.label_en.rstrip("?")
        if label not in labels:
            labels.append(label)
    doctor = db.get(Doctor, ps.doctor_id) if ps.doctor_id else None
    return QueueEntry(
        id=ps.id,
        token_no=ps.token_no,
        name=ps.name,
        age=ps.age,
        sex=ps.sex,
        language=ps.language,
        status=ps.status,
        chief_complaint_en=chief_complaint(findings),
        symptoms_en=labels,
        waiting_min=waiting_minutes(ps.submitted_at or ps.created_at),
        submitted_at=as_utc(ps.submitted_at) if ps.submitted_at else None,
        created_at=as_utc(ps.created_at),
        doctor_name=doctor.name if doctor else None,
        awaiting_answer=open_question(db, ps.id) is not None,
        closed_at=as_utc(ps.closed_at) if ps.closed_at else None,
    )


def sort_queue(entries: list[QueueEntry]) -> list[QueueEntry]:
    """Visits being read first, then first come, first served by when they were sent."""
    return sorted(
        entries,
        key=lambda e: (
            _STATUS_ORDER.get(e.status, 3),
            e.submitted_at or e.created_at or datetime.max.replace(tzinfo=timezone.utc),
            e.id,
        ),
    )


def queue_ahead(db: DbSession, ps: PatientSession) -> int:
    """How many submitted patients the doctor will likely see before this one."""
    if ps.status != "waiting":
        return 0
    waiting = [queue_entry(db, s) for s in db.exec(
        select(PatientSession).where(PatientSession.status == "waiting")
    )]
    ordered = sort_queue(waiting)
    ids = [e.id for e in ordered]
    return ids.index(ps.id) if ps.id in ids else 0


def patient_state(db: DbSession, ps: PatientSession) -> PatientState:
    assert ps.id is not None
    findings = list(db.exec(select(Finding).where(Finding.session_id == ps.id).order_by(Finding.id)))
    q = open_question(db, ps.id)
    rx = approved_prescription(db, ps.id)
    return PatientState(
        id=ps.id,
        token_no=ps.token_no,
        name=ps.name,
        age=ps.age,
        sex=ps.sex,
        language=ps.language,
        status=ps.status,
        queue_ahead=queue_ahead(db, ps),
        doctor=doctor_out(db.get(Doctor, ps.doctor_id) if ps.doctor_id else None),
        question=question_out(q) if q else None,
        prescription=prescription_out(db, rx) if rx and ps.status == "done" else None,
        symptoms=[{"patient_words": f.patient_words, "label_en": f.label_en} for f in present(findings)],
    )
