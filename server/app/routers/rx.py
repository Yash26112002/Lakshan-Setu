"""
Prescription / explain-back:
  POST /api/sessions/{id}/rx           doctor: parse dictation into medicine rows
  POST /api/doctor/rx/preview          doctor: Hindi lines + dose slots for rows being edited
  POST /api/sessions/{id}/rx/approve   doctor: send the prescription to the patient
  GET  /api/sessions/{id}/rx           patient: 404 until the doctor sends it
"""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session as DbSession, select

from ..auth import current_doctor
from ..db import get_session
from ..models import Doctor, Prescription, Session as PatientSession
from ..pipeline.consult import load_advice
from ..pipeline.rx_explain import explain_items
from ..pipeline.rx_parse import RxItem, parse_dictation
from ..schemas import (
    PrescriptionOut,
    RxApproveRequest,
    RxApproveResponse,
    RxItemSchema,
    RxLineOut,
    RxParseRequest,
    RxParseResponse,
    RxPreviewRequest,
)
from ..views import approved_prescription, prescription_out, rx_line

router = APIRouter()


def _items_to_json(items: list[RxItem]) -> str:
    return json.dumps([asdict(i) for i in items], ensure_ascii=False)


def _schema_to_rx(s: RxItemSchema) -> RxItem:
    return RxItem(**s.model_dump())


def _get_or_create(db: DbSession, session_id: int) -> Prescription:
    rx = db.exec(select(Prescription).where(Prescription.session_id == session_id)).first()
    if rx is None:
        rx = Prescription(session_id=session_id)
    return rx


@router.post("/sessions/{session_id}/rx", response_model=RxParseResponse, status_code=200)
def rx_parse(
    session_id: int,
    body: RxParseRequest,
    db: DbSession = Depends(get_session),
    _doctor: Doctor = Depends(current_doctor),
) -> RxParseResponse:
    items = parse_dictation(body.dictation_en)
    if not items:
        raise HTTPException(status_code=422, detail="Could not find any medicine in the dictation")

    explanation = explain_items(items, "hi")
    explanation_pa = explain_items(items, "pa")
    rx = _get_or_create(db, session_id)
    rx.dictation_en = body.dictation_en
    rx.items_json = _items_to_json(items)
    rx.explanation_hi = explanation
    rx.explanation_pa = explanation_pa
    rx.approved_at = None
    db.add(rx)
    db.commit()

    return RxParseResponse(
        items=[RxItemSchema(**asdict(i)) for i in items],
        explanation_hi=explanation,
        explanation_pa=explanation_pa,
    )


@router.post("/doctor/rx/preview", response_model=list[RxLineOut])
def rx_preview(body: RxPreviewRequest, _doctor: Doctor = Depends(current_doctor)) -> list[RxLineOut]:
    return [rx_line(_schema_to_rx(i)) for i in body.items if i.medicine.strip()]


@router.post("/sessions/{session_id}/rx/approve", response_model=RxApproveResponse)
async def rx_approve(
    session_id: int,
    body: RxApproveRequest,
    db: DbSession = Depends(get_session),
    doctor: Doctor = Depends(current_doctor),
) -> RxApproveResponse:
    ps = db.get(PatientSession, session_id)
    if not ps:
        raise HTTPException(status_code=404, detail="Session not found")
    items = [_schema_to_rx(i) for i in body.items if i.medicine.strip()]
    if not items and not body.advice_codes and not body.custom_advice_en:
        raise HTTPException(status_code=422, detail="Add at least one medicine or one piece of advice")

    advice_by_code = {a["code"]: a for a in load_advice()}
    advice = [advice_by_code[c] for c in body.advice_codes if c in advice_by_code]

    # Translate custom advice to Hindi if provided
    if body.custom_advice_en and body.custom_advice_en.strip():
        from ..providers.translate import translate
        advice_hi = await translate(body.custom_advice_en, "en-IN", "hi-IN") or body.custom_advice_en
        # A Punjabi patient reads and hears Punjabi; others keep Hindi only.
        advice_pa = (await translate(body.custom_advice_en, "en-IN", "pa-IN") or "") if ps.language == "pa" else ""
        custom_item = {
            "code": "custom_advice",
            "en": body.custom_advice_en.strip(),
            "hi": advice_hi,
            "pa": advice_pa,
        }
        advice.append(custom_item)

    now = datetime.now(timezone.utc)
    rx = _get_or_create(db, session_id)
    rx.items_json = _items_to_json(items)
    rx.explanation_hi = body.explanation_hi or explain_items(items, "hi")
    rx.explanation_pa = body.explanation_pa or explain_items(items, "pa")
    rx.advice_json = json.dumps(advice, ensure_ascii=False)
    rx.follow_up_days = body.follow_up_days
    rx.notes_en = body.notes_en.strip()
    rx.doctor_id = doctor.id
    rx.approved_at = now
    db.add(rx)

    ps.status = "done"
    ps.closed_at = now
    ps.doctor_id = ps.doctor_id or doctor.id
    db.add(ps)
    db.commit()

    return RxApproveResponse(approved_at=now)


@router.get("/sessions/{session_id}/rx", response_model=PrescriptionOut)
def rx_poll(
    session_id: int,
    db: DbSession = Depends(get_session),
) -> PrescriptionOut:
    rx = approved_prescription(db, session_id)
    if not rx:
        raise HTTPException(status_code=404, detail="No approved prescription yet")
    return prescription_out(db, rx)
