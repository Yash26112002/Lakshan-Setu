"""Step 8: Build the doctor's structured English history."""
from __future__ import annotations

from sqlmodel import Session as DbSession, select

from ..models import Alert, Finding, FollowUp, Session as PatientSession, Utterance
from ..schemas import FindingOut, History, TranscriptEntry
from .lexicon import match_phrases


def _not_understood_spans(utterances: list[Utterance]) -> list[dict[str, str | None]]:
    """Any stretch of 3+ words in an utterance that no lexicon phrase matched."""
    result: list[dict[str, str | None]] = []
    for u in utterances:
        text = u.text_original
        matches = match_phrases(text)
        covered = [False] * len(text)
        for m in matches:
            for idx in range(max(0, m.span[0]), min(len(text), m.span[1])):
                covered[idx] = True

        # Collect uncovered contiguous segments
        segments: list[str] = []
        buf: list[str] = []
        for idx, ch in enumerate(text):
            if not covered[idx]:
                buf.append(ch)
            else:
                if buf:
                    segments.append("".join(buf).strip(" ,।.?!"))
                    buf = []
        if buf:
            segments.append("".join(buf).strip(" ,।.?!"))

        for seg in segments:
            words = [w for w in seg.split() if w]
            if len(words) >= 3:
                result.append({"text": seg, "english_gist": u.english_gist})
    return result


def build_history(db: DbSession, patient_session: PatientSession) -> History:
    sid = patient_session.id
    utterances = list(
        db.exec(
            select(Utterance).where(Utterance.session_id == sid).order_by(Utterance.id)
        )
    )
    findings = list(
        db.exec(
            select(Finding).where(Finding.session_id == sid).order_by(Finding.id)
        )
    )
    alerts = list(
        db.exec(
            select(Alert).where(Alert.session_id == sid).order_by(Alert.id)
        )
    )
    follow_ups = list(
        db.exec(
            select(FollowUp).where(FollowUp.session_id == sid)
        )
    )
    fu_by_finding = {fu.finding_id: fu for fu in follow_ups}

    # Chief complaint: first red-flag-linked finding (or alert), else first finding
    chief_complaint_en = "No symptoms recorded yet"
    if findings:
        primary = findings[0]
        if alerts:
            for f in findings:
                if f.symptom_code in {"chest_pain", "fainting", "one_sided_weakness", "breathlessness_at_rest", "seizure"}:
                    primary = f
                    break
        chief_complaint_en = primary.label_en.rstrip("?")
        if primary.duration:
            chief_complaint_en = f"{chief_complaint_en}, {primary.duration}"

    findings_out: list[FindingOut] = []
    for f in findings:
        fu = fu_by_finding.get(f.id) if f.id is not None else None
        fu_answer = None
        if fu and fu.answer_text:
            fu_answer = fu.answer_text
        elif fu and fu.answer_code:
            fu_answer = fu.answer_code.replace("_", " ")

        findings_out.append(
            FindingOut(
                id=f.id or 0,
                label_en=f.label_en,
                patient_words=f.patient_words,
                duration=f.duration,
                pattern=f.pattern,
                follow_up_answer=fu_answer,
                verified=f.verified,
            )
        )

    return History(
        session={
            "id": patient_session.id,
            "token_no": patient_session.token_no,
            "name": patient_session.name,
            "age": patient_session.age,
            "sex": patient_session.sex,
            "triage": patient_session.triage,
        },
        alerts=[
            {
                "level": a.level,
                "alert_en": a.alert_en,
                "trigger_words": a.trigger_words,
            }
            for a in alerts
        ],
        chief_complaint_en=chief_complaint_en,
        findings=findings_out,
        not_understood=_not_understood_spans(utterances),
        asked_for_medicine=patient_session.asked_for_medicine,
        transcript=[
            TranscriptEntry(
                at=u.created_at.strftime("%H:%M"),
                text=u.text_original,
                source=u.source,
            )
            for u in utterances
        ],
    )
