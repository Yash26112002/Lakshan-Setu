"""Patient side of a visit: sign in, speak, send to doctor, answer, get medicines."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlmodel import Session as DbSession, func, select

from ..db import get_session
from ..models import Doctor, DoctorQuestion, FollowUp, Session as PatientSession
from ..pdf import build_prescription_pdf
from ..pipeline.consult import option_label, question_template, resolve_answer
from ..pipeline.run import (
    _update_triage,
    mark_submitted,
    process_follow_up_answer,
    process_utterance,
)
from ..providers.translate import translate
from ..schemas import (
    AnswerQuestionRequest,
    CreateSessionRequest,
    CreateSessionResponse,
    FinishResponse,
    FollowUpAnswer,
    PatientState,
    TurnResult,
    UtteranceRequest,
)
from ..views import approved_prescription, patient_state, prescription_out

router = APIRouter()

_FINISH_SAY_HI = "आपकी बात डॉक्टर साहब तक पहुँच गई है।"


def _get_visit(db: DbSession, session_id: int) -> PatientSession:
    ps = db.get(PatientSession, session_id)
    if not ps:
        raise HTTPException(status_code=404, detail="Session not found")
    return ps


@router.post("/sessions", response_model=CreateSessionResponse, status_code=201)
def create_session(
    body: CreateSessionRequest,
    db: DbSession = Depends(get_session),
) -> CreateSessionResponse:
    max_token = db.exec(select(func.max(PatientSession.token_no))).one() or 0
    ps = PatientSession(
        token_no=max_token + 1,
        name=body.name.strip(),
        age=body.age,
        sex=body.sex,
    )
    db.add(ps)
    db.commit()
    db.refresh(ps)
    assert ps.id is not None
    return CreateSessionResponse(id=ps.id, token_no=ps.token_no)


@router.get("/sessions/{session_id}/state", response_model=PatientState)
def get_state(session_id: int, db: DbSession = Depends(get_session)) -> PatientState:
    """The patient screen polls this to follow the visit live."""
    return patient_state(db, _get_visit(db, session_id))


@router.post("/sessions/{session_id}/utterances", response_model=TurnResult)
def add_utterance(
    session_id: int,
    body: UtteranceRequest,
    db: DbSession = Depends(get_session),
) -> TurnResult:
    ps = _get_visit(db, session_id)
    return process_utterance(
        db=db,
        patient_session=ps,
        text=body.text,
        source=body.source,
        english_gist=body.english_gist,
        in_consult=ps.status not in ("intake", "follow_up"),
    )


@router.post("/sessions/{session_id}/follow-ups/{follow_up_id}", response_model=TurnResult)
def answer_follow_up(
    session_id: int,
    follow_up_id: int,
    body: FollowUpAnswer,
    db: DbSession = Depends(get_session),
) -> TurnResult:
    ps = _get_visit(db, session_id)
    fu = db.get(FollowUp, follow_up_id)
    if not fu or fu.session_id != session_id:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    return process_follow_up_answer(
        db=db,
        patient_session=ps,
        follow_up=fu,
        text=body.text,
        code=body.code,
    )


@router.post("/sessions/{session_id}/finish", response_model=FinishResponse)
def finish_session(
    session_id: int,
    db: DbSession = Depends(get_session),
) -> FinishResponse:
    """Patient pressed "send to doctor"."""
    ps = _get_visit(db, session_id)
    mark_submitted(db, ps)
    return FinishResponse(token_no=ps.token_no, say_hi=_FINISH_SAY_HI)


@router.post("/sessions/{session_id}/questions/{question_id}/answer", response_model=PatientState)
async def answer_doctor_question(
    session_id: int,
    question_id: int,
    body: AnswerQuestionRequest,
    db: DbSession = Depends(get_session),
) -> PatientState:
    ps = _get_visit(db, session_id)
    q = db.get(DoctorQuestion, question_id)
    if not q or q.session_id != session_id:
        raise HTTPException(status_code=404, detail="Question not found")
    if q.answered_at is not None:
        raise HTTPException(status_code=409, detail="This question was already answered")

    options = json.loads(q.options_json or "[]")
    text = (body.text or "").strip()

    if body.code:
        if not any(o.get("code") == body.code for o in options):
            raise HTTPException(status_code=422, detail="Unknown option")
        q.answer_code = body.code
        q.answer_text = option_label(options, body.code, "hi")
        q.answer_en = option_label(options, body.code, "en")
    elif text:
        q.answer_text = text
        code = resolve_answer(q.kind, options, text)
        if code:
            q.answer_code = code
        # Spoken answers can carry new symptoms or danger signs: run the pipeline.
        turn = process_utterance(db, ps, text, source=body.source, in_consult=True)
        # Always give the doctor a full English rendering of what the patient said,
        # not just a short Yes/No label, so the detail is not lost behind Hindi.
        gist = await translate(text, "hi-IN", "en-IN")
        if not gist and turn.matches:
            gist = "Mentions: " + ", ".join(dict.fromkeys(m.label_en for m in turn.matches))
        if not gist and code:
            gist = option_label(options, code, "en")
        q.answer_en = gist
    else:
        raise HTTPException(status_code=422, detail="Send a spoken answer or tap an option")

    q.answered_at = datetime.now(timezone.utc)
    db.add(q)
    db.commit()

    # "Yes" to e.g. "Do you sweat with the pain?" is a symptom too: re-check red flags.
    tpl = question_template(q.template_id) if q.template_id else None
    if tpl and tpl.get("yes_code") and q.answer_code == "yes":
        _update_triage(db, ps, extra_codes={tpl["yes_code"]})
    db.refresh(ps)
    return patient_state(db, ps)


@router.get("/sessions/{session_id}/prescription.pdf")
def prescription_pdf(session_id: int, db: DbSession = Depends(get_session)) -> Response:
    ps = _get_visit(db, session_id)
    rx = approved_prescription(db, session_id)
    if not rx:
        raise HTTPException(status_code=404, detail="The doctor has not sent a prescription yet")
    doctor = db.get(Doctor, rx.doctor_id) if rx.doctor_id else None
    pdf_bytes = build_prescription_pdf(db, ps, prescription_out(db, rx), doctor)
    filename = f"lakshan-setu-prescription-{ps.token_no}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
