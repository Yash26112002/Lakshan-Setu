"""Step 7 & orchestrator: process_utterance and process_follow_up_answer."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Session as DbSession, select

from ..models import Alert, Finding, FollowUp, Session as PatientSession, Utterance
from ..schemas import FollowUpQuestion, MatchResult, TurnResult
from .extract import extract_details
from .followup import pick_next_follow_up, resolve_follow_up_answer
from .intents import detect_intents
from .lexicon import load_phrases, load_symptoms, match_phrases
from .normalise import normalise
from .red_flags import evaluate_red_flags

_MEDICINE_REPLY_HI = "दवा डॉक्टर साहब ही बताएंगे। आप अपनी तकलीफ़ बताते रहिए।"
_ACK_REPLY_HI = "ठीक है, और कुछ?"
_FINISH_REPLY_HI = "आपकी बात डॉक्टर साहब तक पहुँच गई है।"
_REPEAT_FALLBACK_HI = "माफ़ कीजिए, फिर से बोलिए।"


def _symptom_label(code: str) -> str:
    symptoms = load_symptoms()
    if code in symptoms:
        return symptoms[code]["label"]
    return code.replace("_", " ").capitalize()


def _session_symptom_codes(db: DbSession, session_id: int) -> set[str]:
    findings = list(db.exec(select(Finding).where(Finding.session_id == session_id)))
    codes = {f.symptom_code for f in findings}
    follow_ups = list(
        db.exec(
            select(FollowUp).where(
                FollowUp.session_id == session_id,
                FollowUp.answer_code.is_not(None),  # type: ignore[union-attr]
            )
        )
    )
    for fu in follow_ups:
        if fu.answer_code:
            codes.add(fu.answer_code)
    return codes


def _update_triage(
    db: DbSession,
    patient_session: PatientSession,
    extra_codes: set[str] | None = None,
) -> Optional[dict[str, str]]:
    """Evaluate red flags, persist any new Alert, and update session.triage."""
    sid = patient_session.id
    assert sid is not None

    codes = _session_symptom_codes(db, sid)
    if extra_codes:
        codes |= extra_codes

    existing_alerts = list(db.exec(select(Alert).where(Alert.session_id == sid)))
    raised_ids = {a.rule_id for a in existing_alerts}

    new_rules = evaluate_red_flags(codes, raised_ids)
    latest_alert_dict: Optional[dict[str, str]] = None

    if new_rules:
        findings = list(db.exec(select(Finding).where(Finding.session_id == sid)))
        trigger_words = " … ".join(f.patient_words for f in findings)
        for rule in new_rules:
            alert_row = Alert(
                session_id=sid,
                rule_id=rule.id,
                level=rule.level,
                alert_en=rule.alert_en,
                trigger_words=trigger_words,
            )
            db.add(alert_row)
            latest_alert_dict = {
                "level": rule.level,
                "alert_en": rule.alert_en,
                "alert_hi": rule.alert_hi,
            }
        patient_session.triage = "red"
    elif patient_session.triage != "red":
        # Keep amber if chest_pain hasn't been cleared or there is an open follow-up
        open_fus = list(
            db.exec(
                select(FollowUp).where(
                    FollowUp.session_id == sid,
                    FollowUp.answered_at.is_(None),  # type: ignore[union-attr]
                )
            )
        )
        if "chest_pain" in codes and "chest_pain_only" not in codes:
            patient_session.triage = "amber"
        elif open_fus:
            patient_session.triage = "amber"
        else:
            patient_session.triage = "green"

    db.add(patient_session)
    db.commit()
    db.refresh(patient_session)
    return latest_alert_dict


def mark_submitted(db: DbSession, patient_session: PatientSession) -> None:
    """Patient is done talking: put the visit in the doctor's queue."""
    if patient_session.status in ("intake", "follow_up"):
        patient_session.status = "waiting"
        patient_session.submitted_at = datetime.now(timezone.utc)
        db.add(patient_session)
        db.commit()
        db.refresh(patient_session)


def process_utterance(
    db: DbSession,
    patient_session: PatientSession,
    text: str,
    source: str = "browser",
    english_gist: Optional[str] = None,
    in_consult: bool = False,
) -> TurnResult:
    """Run pipeline steps 1-7 on one patient utterance and persist results.

    in_consult=True is used for answers to the doctor's questions: findings and
    red flags are still extracted, but the app asks no questions of its own and
    "बस" does not end the visit.
    """
    sid = patient_session.id
    assert sid is not None

    norm = normalise(text)
    utterance = Utterance(
        session_id=sid,
        text_original=text,
        text_normalised=norm.normalised,
        source=source,
        english_gist=english_gist,
    )
    db.add(utterance)
    db.commit()

    intents = detect_intents(text)
    if intents.medicine_request:
        patient_session.asked_for_medicine = True
        db.add(patient_session)

    matches = match_phrases(norm)
    match_results: list[MatchResult] = []
    candidate_phrase_ids: list[str] = []
    finding_by_phrase: dict[str, Finding] = {}

    for m in matches:
        details = extract_details(text, m.span)
        finding = Finding(
            session_id=sid,
            phrase_id=m.phrase_id,
            symptom_code=m.symptom_code,
            label_en=m.label_en,
            patient_words=m.patient_words,
            span_start=m.span[0],
            span_end=m.span[1],
            duration=details.duration,
            pattern=details.pattern,
            status="needs_follow_up" if m.needs_follow_up else "confirmed",
            verified=m.verified,
        )
        db.add(finding)
        db.commit()
        db.refresh(finding)

        finding_by_phrase[m.phrase_id] = finding
        if m.needs_follow_up:
            candidate_phrase_ids.append(m.phrase_id)

        match_results.append(
            MatchResult(
                phrase_id=m.phrase_id,
                patient_words=m.patient_words,
                span=[m.span[0], m.span[1]],
                label_en=m.label_en,
                needs_follow_up=m.needs_follow_up,
                verified=m.verified,
            )
        )

    # Check red flags after utterance
    alert_dict = _update_triage(db, patient_session)

    # Pick follow-up if needed (and not already red-flagged or finishing)
    follow_up_out: Optional[FollowUpQuestion] = None
    existing_fus = list(db.exec(select(FollowUp).where(FollowUp.session_id == sid)))
    asked_phrase_ids = set()
    for fu in existing_fus:
        f_row = db.get(Finding, fu.finding_id)
        if f_row:
            asked_phrase_ids.add(f_row.phrase_id)

    session_codes = _session_symptom_codes(db, sid)
    next_entry = None
    if alert_dict is None and not intents.finish and not in_consult:
        next_entry = pick_next_follow_up(
            candidate_phrase_ids=candidate_phrase_ids,
            asked_phrase_ids=asked_phrase_ids,
            total_asked_count=len(existing_fus),
            utterance_text=text,
            session_codes=session_codes,
        )

    if next_entry and next_entry.follow_up and next_entry.id in finding_by_phrase:
        target_finding = finding_by_phrase[next_entry.id]
        options = next_entry.follow_up.get("options", [])
        question_hi = next_entry.follow_up["question_hi"]
        fu_row = FollowUp(
            session_id=sid,
            finding_id=target_finding.id or 0,
            question_hi=question_hi,
            options_json=json.dumps(options, ensure_ascii=False),
        )
        db.add(fu_row)
        if patient_session.status in ("intake", "follow_up"):
            patient_session.status = "follow_up"
        db.add(patient_session)
        db.commit()
        db.refresh(fu_row)

        # Re-evaluate triage so open follow-up sets amber if green
        if patient_session.triage == "green":
            patient_session.triage = "amber"
            db.add(patient_session)
            db.commit()

        follow_up_out = FollowUpQuestion(
            id=fu_row.id or 0,
            question_hi=question_hi,
            options=options,
        )

    # Step 7: say_hi priority: alert > medicine_request > follow_up > short ack
    if alert_dict is not None:
        say_hi = alert_dict["alert_hi"]
    elif intents.medicine_request:
        say_hi = _MEDICINE_REPLY_HI
    elif follow_up_out is not None:
        say_hi = follow_up_out.question_hi
    elif intents.finish and not in_consult:
        mark_submitted(db, patient_session)
        say_hi = _FINISH_REPLY_HI
    elif intents.repeat:
        say_hi = existing_fus[-1].question_hi if existing_fus else _REPEAT_FALLBACK_HI
    else:
        say_hi = _ACK_REPLY_HI

    return TurnResult(
        matches=match_results,
        follow_up=follow_up_out,
        alert=alert_dict,
        medicine_request=intents.medicine_request,
        say_hi=say_hi,
        triage=patient_session.triage,
    )


def process_follow_up_answer(
    db: DbSession,
    patient_session: PatientSession,
    follow_up: FollowUp,
    text: Optional[str] = None,
    code: Optional[str] = None,
) -> TurnResult:
    """Resolve a follow-up answer (spoken or tapped), update Finding & red flags."""
    sid = patient_session.id
    assert sid is not None

    finding = db.get(Finding, follow_up.finding_id)
    if not finding:
        return TurnResult(say_hi=_ACK_REPLY_HI, triage=patient_session.triage)

    resolved_code = resolve_follow_up_answer(finding.phrase_id, text=text, code=code)
    if resolved_code is None:
        # Ambiguous / no keyword hit: keep the follow-up card on screen
        options = json.loads(follow_up.options_json)
        return TurnResult(
            follow_up=FollowUpQuestion(
                id=follow_up.id or 0,
                question_hi=follow_up.question_hi,
                options=options,
            ),
            say_hi=follow_up.question_hi,
            triage=patient_session.triage,
        )

    # Record answer
    follow_up.answer_code = resolved_code
    if text:
        follow_up.answer_text = text
    else:
        # Look up label_hi for tapped option
        options = json.loads(follow_up.options_json)
        label_hi = next((o["label_hi"] for o in options if o["code"] == resolved_code), resolved_code)
        follow_up.answer_text = label_hi
    follow_up.answered_at = datetime.now(timezone.utc)
    db.add(follow_up)

    # Update Finding (keep chest_pain as primary code if seene_mein_dard)
    if finding.phrase_id != "seene_mein_dard":
        finding.symptom_code = resolved_code
        finding.label_en = _symptom_label(resolved_code)
    else:
        finding.label_en = _symptom_label("chest_pain")
    finding.status = "resolved"
    db.add(finding)

    if patient_session.status == "follow_up":
        patient_session.status = "intake"
    db.add(patient_session)
    db.commit()

    alert_dict = _update_triage(db, patient_session, extra_codes={resolved_code})

    say_hi = alert_dict["alert_hi"] if alert_dict else _ACK_REPLY_HI
    return TurnResult(
        alert=alert_dict,
        say_hi=say_hi,
        triage=patient_session.triage,
    )
