"""Doctor side: queue, stats, patient history, questions to the patient.

A visit closes when the doctor sends a prescription (routers/rx.py) or closes it without one
(POST /doctor/sessions/{id}/close, for a visit that is not needed: a test entry, a patient who left).
Every endpoint here needs a signed-in doctor (Authorization: Bearer <token>).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session as DbSession, col, select

from ..auth import current_doctor
from ..db import get_session
from ..models import (
    ACTIVE_STATUSES,
    CLOSED_STATUSES,
    Doctor,
    DoctorQuestion,
    Finding,
    Session as PatientSession,
)
from ..pipeline.consult import load_advice, load_question_templates, question_template
from ..pipeline.summary import build_history
from ..providers.translate import translate
from ..schemas import (
    AdviceItem,
    AskQuestionRequest,
    ConsultQuestionOut,
    DoctorStats,
    FindingOut,
    HealthResponse,
    History,
    PatchFinding,
    QuestionTemplate,
    QueueEntry,
)
from ..views import (
    approved_prescription,
    as_utc,
    finding_out,
    open_question,
    prescription_out,
    question_out,
    queue_entry,
    sort_queue,
)

router = APIRouter(dependencies=[Depends(current_doctor)])


def _has_latin_letters(text: str) -> bool:
    """True if the text contains any A–Z letter (English words mixed in)."""
    return any(ch.isascii() and ch.isalpha() for ch in text)


def _visit(db: DbSession, session_id: int) -> PatientSession:
    ps = db.get(PatientSession, session_id)
    if not ps:
        raise HTTPException(status_code=404, detail="Session not found")
    return ps


@router.get("/doctor/queue", response_model=list[QueueEntry])
def get_queue(db: DbSession = Depends(get_session)) -> list[QueueEntry]:
    visits = db.exec(select(PatientSession).where(col(PatientSession.status).in_(ACTIVE_STATUSES)))
    return sort_queue([queue_entry(db, ps) for ps in visits])


@router.get("/doctor/completed", response_model=list[QueueEntry])
def get_completed(db: DbSession = Depends(get_session)) -> list[QueueEntry]:
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    visits = db.exec(
        select(PatientSession)
        .where(col(PatientSession.status).in_(CLOSED_STATUSES))
        .order_by(col(PatientSession.closed_at).desc())
    )
    out = []
    for ps in visits:
        closed = ps.closed_at
        if closed and (closed if closed.tzinfo else closed.replace(tzinfo=timezone.utc)) < since:
            continue
        out.append(queue_entry(db, ps))
    return out[:30]


@router.get("/doctor/stats", response_model=DoctorStats)
def get_stats(db: DbSession = Depends(get_session)) -> DoctorStats:
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    visits = list(db.exec(select(PatientSession)))

    def closed_recently(ps: PatientSession) -> bool:
        if ps.status != "done" or not ps.closed_at:
            return False
        c = ps.closed_at if ps.closed_at.tzinfo else ps.closed_at.replace(tzinfo=timezone.utc)
        return c >= since

    active = [v for v in visits if v.status in ACTIVE_STATUSES]
    return DoctorStats(
        speaking=sum(v.status == "intake" for v in active),
        waiting=sum(v.status == "waiting" for v in active),
        in_consult=sum(v.status == "in_consult" for v in active),
        done_today=sum(closed_recently(v) for v in visits),
    )


@router.get("/doctor/question-templates", response_model=list[QuestionTemplate])
def get_question_templates() -> list[QuestionTemplate]:
    return [QuestionTemplate(**q) for q in load_question_templates()]


@router.get("/doctor/advice-templates", response_model=list[AdviceItem])
def get_advice_templates() -> list[AdviceItem]:
    return [AdviceItem(**a) for a in load_advice()]


@router.get("/doctor/sessions/{session_id}", response_model=History)
def get_session_history(
    session_id: int,
    db: DbSession = Depends(get_session),
) -> History:
    ps = _visit(db, session_id)
    history = build_history(db, ps)
    doctor = db.get(Doctor, ps.doctor_id) if ps.doctor_id else None
    history.session.update(
        {
            "status": ps.status,
            "doctor_name": doctor.name if doctor else None,
            "submitted_at": as_utc(ps.submitted_at).isoformat() if ps.submitted_at else None,
        }
    )
    questions = db.exec(
        select(DoctorQuestion).where(DoctorQuestion.session_id == session_id).order_by(DoctorQuestion.id)
    )
    history.questions = [question_out(q) for q in questions]
    rx = approved_prescription(db, session_id)
    history.prescription = prescription_out(db, rx) if rx else None
    return history


@router.post("/doctor/sessions/{session_id}/open", response_model=HealthResponse)
def open_visit(
    session_id: int,
    db: DbSession = Depends(get_session),
    doctor: Doctor = Depends(current_doctor),
) -> HealthResponse:
    """Doctor opened the visit: the patient's screen now says the doctor is reading."""
    ps = _visit(db, session_id)
    if ps.status == "waiting" or (ps.status == "in_consult" and ps.doctor_id is None):
        ps.status = "in_consult"
        ps.doctor_id = doctor.id
        db.add(ps)
        db.commit()
    return HealthResponse(ok=True)


@router.post("/doctor/sessions/{session_id}/close", response_model=HealthResponse)
def close_visit(
    session_id: int,
    db: DbSession = Depends(get_session),
    doctor: Doctor = Depends(current_doctor),
) -> HealthResponse:
    """Close a visit without a prescription (status "seen"). The patient's screen shows "the doctor has seen
    what you said". A visit that already has a prescription cannot be closed again."""
    ps = _visit(db, session_id)
    if ps.status in CLOSED_STATUSES:
        raise HTTPException(status_code=409, detail="This visit is already closed")
    ps.status = "seen"
    ps.closed_at = datetime.now(timezone.utc)
    ps.doctor_id = ps.doctor_id or doctor.id
    db.add(ps)
    db.commit()
    return HealthResponse(ok=True)


@router.post("/doctor/sessions/{session_id}/questions", response_model=ConsultQuestionOut, status_code=201)
async def ask_question(
    session_id: int,
    body: AskQuestionRequest,
    db: DbSession = Depends(get_session),
    doctor: Doctor = Depends(current_doctor),
) -> ConsultQuestionOut:
    ps = _visit(db, session_id)
    if ps.status in ("done", "seen"):
        raise HTTPException(status_code=409, detail="This visit is closed")
    if open_question(db, session_id):
        raise HTTPException(status_code=409, detail="Wait for the patient to answer the last question first")

    template_id = None
    text_pa = ""
    text_mr = ""
    if body.template_id:
        tpl = question_template(body.template_id)
        if not tpl:
            raise HTTPException(status_code=404, detail="Unknown question template")
        template_id, text_en, text_hi, kind, options = tpl["id"], tpl["en"], tpl["hi"], tpl["kind"], tpl["options"]
        text_pa = tpl.get("pa", "")
        text_mr = tpl.get("mr", "")
    else:
        text_en = (body.text_en or "").strip()
        text_hi = (body.text_hi or "").strip()
        # The doctor's own questions are answered by speaking or typing.
        kind, options = "free", []
        # The doctor may type English or code-mixed Hinglish into the Hindi box.
        # If the "Hindi" text has any English letters, translate the whole thing so
        # the patient gets pure Hindi they can read and hear — never Hinglish.
        if text_hi and _has_latin_letters(text_hi):
            source = text_en or text_hi
            text_en = text_en or text_hi
            text_hi = await translate(source, "en-IN", "hi-IN") or ""
            if not text_hi:
                raise HTTPException(
                    status_code=422,
                    detail="Translation needs a Sarvam key. Type the question in Hindi, or pick a ready-made one.",
                )
        if not text_hi and text_en:
            text_hi = await translate(text_en, "en-IN", "hi-IN") or ""
            if not text_hi:
                raise HTTPException(
                    status_code=422,
                    detail="English translation needs a Sarvam key. Type the question in Hindi, or pick a ready-made one.",
                )
        if not text_hi:
            raise HTTPException(status_code=422, detail="Write the question first")
        if not text_en:
            text_en = await translate(text_hi, "hi-IN", "en-IN") or ""

    # Punjabi patients read and hear Punjabi: use the template's text, else translate.
    if ps.language == "pa" and not text_pa and text_en:
        text_pa = await translate(text_en, "en-IN", "pa-IN") or ""
    if ps.language == "mr" and not text_mr and text_en:
        text_mr = await translate(text_en, "en-IN", "mr-IN") or ""

    q = DoctorQuestion(
        session_id=session_id,
        doctor_id=doctor.id,
        template_id=template_id,
        text_en=text_en,
        text_hi=text_hi,
        text_pa=text_pa,
        text_mr=text_mr,
        kind=kind,
        options_json=json.dumps(options, ensure_ascii=False),
    )
    db.add(q)
    if ps.status in ("waiting", "intake"):
        ps.status = "in_consult"
    if ps.doctor_id is None:
        ps.doctor_id = doctor.id
    db.add(ps)
    db.commit()
    db.refresh(q)
    return question_out(q)


@router.delete("/doctor/sessions/{session_id}/questions/{question_id}", response_model=HealthResponse)
def withdraw_question(
    session_id: int,
    question_id: int,
    db: DbSession = Depends(get_session),
) -> HealthResponse:
    q = db.get(DoctorQuestion, question_id)
    if not q or q.session_id != session_id:
        raise HTTPException(status_code=404, detail="Question not found")
    if q.answered_at is not None:
        raise HTTPException(status_code=409, detail="Already answered")
    db.delete(q)
    db.commit()
    return HealthResponse(ok=True)


@router.patch("/doctor/findings/{finding_id}", response_model=FindingOut)
def patch_finding(
    finding_id: int,
    body: PatchFinding,
    db: DbSession = Depends(get_session),
) -> FindingOut:
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(status_code=404, detail="Finding not found")

    if body.label_en is not None:
        f.label_en = body.label_en
    if body.duration is not None:
        f.duration = body.duration
    if body.status is not None:
        f.status = body.status

    db.add(f)
    db.commit()
    db.refresh(f)

    return finding_out(f)
