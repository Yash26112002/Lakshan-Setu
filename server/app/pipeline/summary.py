"""Step 8: Build the doctor's structured English history."""
from __future__ import annotations

from sqlmodel import Session as DbSession, select

from ..models import Finding, Session as PatientSession, Utterance
from ..schemas import History, TranscriptEntry
from ..views import chief_complaint, finding_out


def build_history(db: DbSession, patient_session: PatientSession) -> History:
    sid = patient_session.id
    utterances = list(db.exec(select(Utterance).where(Utterance.session_id == sid).order_by(Utterance.id)))
    findings = list(db.exec(select(Finding).where(Finding.session_id == sid).order_by(Finding.id)))

    return History(
        session={
            "id": patient_session.id,
            "token_no": patient_session.token_no,
            "name": patient_session.name,
            "age": patient_session.age,
            "sex": patient_session.sex,
            "language": patient_session.language,
        },
        chief_complaint_en=chief_complaint(findings),
        findings=[finding_out(f) for f in findings],
        asked_for_medicine=patient_session.asked_for_medicine,
        transcript=[
            TranscriptEntry(
                at=u.created_at.strftime("%H:%M"),
                text=u.text_original,
                source=u.source,
                english_gist=u.english_gist,
            )
            for u in utterances
        ],
    )
