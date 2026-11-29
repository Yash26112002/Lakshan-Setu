"""Patient side of a visit: sign in, speak, send to doctor, answer, get medicines."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from sqlmodel import Session as DbSession, func, select

from .. import ratelimit as rl
from ..config import get_settings
from ..db import get_session
from ..languages import sarvam_code
from ..models import Doctor, DoctorQuestion, Session as PatientSession
from ..pdf import build_prescription_pdf
from ..pipeline.consult import option_label, resolve_answer
from ..pipeline.run import mark_submitted, process_utterance, reply_text
from ..providers.translate import translate
from ..schemas import (
    AnswerQuestionRequest,
    CreateSessionRequest,
    CreateSessionResponse,
    FinishResponse,
    PatientState,
    PrescriptionLink,
    TurnResult,
    UtteranceRequest,
)
from ..views import approved_prescription, patient_state, prescription_out
from ..visit_auth import (
    LINK_LIFETIME,
    check_pdf_link,
    hash_secret,
    new_visit_token,
    patient_visit,
    sign_pdf_link,
    visit_or_doctor,
)

router = APIRouter()


@router.post("/sessions", response_model=CreateSessionResponse, status_code=201)
def create_session(
    body: CreateSessionRequest,
    request: Request,
    db: DbSession = Depends(get_session),
) -> CreateSessionResponse | JSONResponse:
    # Anyone can start a visit, so one address may only start so many an hour (MAX_NEW_VISITS_PER_HOUR).
    key = rl.hashed(rl.client_ip(request))
    wait = rl.retry_after(db, "visit-new", key, get_settings().max_new_visits_per_hour, rl.HOUR)
    if wait is not None:
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many visits started from here. Try again later.", "retry_after": wait},
            headers={"Retry-After": str(wait)},
        )
    rl.record(db, "visit-new", key)
    max_token = db.exec(select(func.max(PatientSession.token_no))).one() or 0
    visit_token = new_visit_token()
    ps = PatientSession(
        token_no=max_token + 1,
        name=body.name.strip(),
        age=body.age,
        sex=body.sex,
        language=body.language,
        visit_token_hash=hash_secret(visit_token),
    )
    db.add(ps)
    db.commit()
    db.refresh(ps)
    assert ps.id is not None
    return CreateSessionResponse(id=ps.id, token_no=ps.token_no, language=ps.language, visit_token=visit_token)


@router.get("/sessions/{session_id}/state", response_model=PatientState)
def get_state(
    ps: PatientSession = Depends(patient_visit), db: DbSession = Depends(get_session)
) -> PatientState:
    """The patient screen polls this to follow the visit live."""
    return patient_state(db, ps)


@router.post("/sessions/{session_id}/utterances", response_model=TurnResult)
async def add_utterance(
    body: UtteranceRequest,
    ps: PatientSession = Depends(patient_visit),
    db: DbSession = Depends(get_session),
) -> TurnResult:
    # The doctor reads English, so give every line the patient adds an English gist.
    english_gist = body.english_gist
    if not english_gist:
        english_gist = await translate(body.text, sarvam_code(ps.language), "en-IN")
    return process_utterance(
        db=db,
        patient_session=ps,
        text=body.text,
        source=body.source,
        english_gist=english_gist,
        in_consult=ps.status != "intake",
    )


@router.post("/sessions/{session_id}/finish", response_model=FinishResponse)
def finish_session(
    ps: PatientSession = Depends(patient_visit),
    db: DbSession = Depends(get_session),
) -> FinishResponse:
    """Patient pressed "send to doctor"."""
    mark_submitted(db, ps)
    return FinishResponse(token_no=ps.token_no, say=reply_text(ps.language, "finish"))


@router.post("/sessions/{session_id}/questions/{question_id}/answer", response_model=PatientState)
async def answer_doctor_question(
    session_id: int,
    question_id: int,
    body: AnswerQuestionRequest,
    ps: PatientSession = Depends(patient_visit),
    db: DbSession = Depends(get_session),
) -> PatientState:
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
        q.answer_text = option_label(options, body.code, ps.language)
        q.answer_en = option_label(options, body.code, "en")
    elif text:
        q.answer_text = text
        code = resolve_answer(q.kind, options, text)
        if code:
            q.answer_code = code
        # Always give the doctor a full English rendering of what the patient said,
        # not just a short Yes/No label, so the detail is not lost.
        translation = await translate(text, sarvam_code(ps.language), "en-IN")
        # The answer can mention new symptoms: record them too. The transcript line
        # carries the same English as every other line the patient spoke.
        turn = process_utterance(db, ps, text, source=body.source, english_gist=translation, in_consult=True)
        gist = translation
        if not gist and code:
            gist = option_label(options, code, "en")
        if not gist and turn.matches:
            has = [m.label_en for m in turn.matches if not m.negated]
            denies = [m.label_en for m in turn.matches if m.negated]
            parts = []
            if has:
                parts.append("Mentions: " + ", ".join(dict.fromkeys(has)))
            if denies:
                parts.append("Denies: " + ", ".join(dict.fromkeys(denies)))
            gist = ". ".join(parts)
        q.answer_en = gist
    else:
        raise HTTPException(status_code=422, detail="Send an answer first")

    q.answered_at = datetime.now(timezone.utc)
    db.add(q)
    db.commit()

    db.refresh(ps)
    return patient_state(db, ps)


@router.post("/sessions/{session_id}/prescription-link", response_model=PrescriptionLink)
def prescription_link(
    session_id: int,
    _visit: PatientSession = Depends(visit_or_doctor),
    db: DbSession = Depends(get_session),
) -> PrescriptionLink:
    """A 5-minute signed address for the PDF. Asked for by the kiosk (visit secret) or a doctor (sign-in)."""
    if not approved_prescription(db, session_id):
        raise HTTPException(status_code=404, detail="The doctor has not sent a prescription yet")
    exp, sig = sign_pdf_link(session_id)
    return PrescriptionLink(
        url=f"/api/sessions/{session_id}/prescription.pdf?exp={exp}&sig={sig}", expires_in=LINK_LIFETIME
    )


@router.get("/sessions/{session_id}/prescription.pdf")
def prescription_pdf(
    session_id: int,
    exp: int = Query(...),
    sig: str = Query(..., max_length=128),
    db: DbSession = Depends(get_session),
) -> Response:
    """Opens only with a link from /prescription-link: signed for this visit and still within its 5 minutes."""
    verdict = check_pdf_link(session_id, exp, sig)
    if verdict == "expired":
        raise HTTPException(status_code=410, detail="This download link has expired. Tap download again.")
    ps = db.get(PatientSession, session_id)
    if verdict != "ok" or ps is None:
        raise HTTPException(status_code=404, detail="Not found")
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
