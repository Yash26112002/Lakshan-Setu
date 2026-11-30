"""Orchestrator: process_utterance records what the patient said and what the lexicon found."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Session as DbSession

from ..languages import reply_language
from ..models import Finding, Session as PatientSession, Utterance
from ..schemas import MatchResult, TurnResult
from .extract import extract_details
from .intents import IntentResult, detect_intents
from .lexicon import LexiconMatch, match_phrases
from .normalise import NormalisedText, normalise

# The app's own short sentences. hr uses the Hindi ones.
_REPLIES: dict[str, dict[str, str]] = {
    "hi": {
        "medicine": "दवा डॉक्टर साहब ही बताएंगे। आप अपनी तकलीफ़ बताते रहिए।",
        "finish": "आपकी बात डॉक्टर साहब तक पहुँच गई है।",
        "repeat": "माफ़ कीजिए, फिर से बोलिए।",
        "ack": "ठीक है, और कुछ?",
    },
    # TODO verify: a Marathi reader should check these.
    "mr": {
        "medicine": "औषध डॉक्टरच सांगतील. तुम्ही तुमचा त्रास सांगत राहा.",
        "finish": "तुमची माहिती डॉक्टरांपर्यंत पोहोचली आहे.",
        "repeat": "माफ करा, कृपया पुन्हा सांगा.",
        "ack": "ठीक आहे, आणखी काही?",
    },
    # TODO verify: a Punjabi reader should check these.
    "pa": {
        "medicine": "ਦਵਾਈ ਡਾਕਟਰ ਸਾਹਿਬ ਹੀ ਦੱਸਣਗੇ। ਤੁਸੀਂ ਆਪਣੀ ਤਕਲੀਫ਼ ਦੱਸਦੇ ਰਹੋ।",
        "finish": "ਤੁਹਾਡੀ ਗੱਲ ਡਾਕਟਰ ਸਾਹਿਬ ਤੱਕ ਪਹੁੰਚ ਗਈ ਹੈ।",
        "repeat": "ਮਾਫ਼ ਕਰਨਾ, ਦੁਬਾਰਾ ਬੋਲੋ।",
        "ack": "ਠੀਕ ਹੈ, ਹੋਰ ਕੁਝ?",
    },
}


def reply_text(language: str, key: str) -> str:
    return _REPLIES[reply_language(language)][key]


def mark_submitted(db: DbSession, patient_session: PatientSession, commit: bool = True) -> None:
    """Patient is done talking: put the visit in the doctor's queue."""
    if patient_session.status == "intake":
        patient_session.status = "waiting"
        patient_session.submitted_at = datetime.now(timezone.utc)
        db.add(patient_session)
    if commit:
        db.commit()
        db.refresh(patient_session)


def _analyse(text: str, lang: str) -> tuple[NormalisedText, list[LexiconMatch], IntentResult]:
    norm = normalise(text, apply_dialect=lang == "hr")
    matches = match_phrases(norm, lang)
    intents = detect_intents(text, has_symptom=any(not m.negated for m in matches))
    return norm, matches, intents


def _match_result(m: LexiconMatch) -> MatchResult:
    return MatchResult(
        phrase_id=m.phrase_id,
        patient_words=m.patient_words,
        span=[m.span[0], m.span[1]],
        label_en=m.label_en,
        ambiguous=m.ambiguous,
        negated=m.negated,
        may_mean=list(m.may_mean),
        verified=m.verified,
    )


def preview_utterance(text: str, language: str) -> TurnResult:
    """What the lexicon finds in one line, for the kiosk to show while the patient is still speaking. Saves nothing:
    the doctor gets the lines only when the patient presses "send to doctor" (see routers/sessions.py, finish).
    So "बस" does not send anything here either; only the button does."""
    _, matches, intents = _analyse(text, language)
    if intents.medicine_request:
        say = reply_text(language, "medicine")
    elif intents.repeat:
        say = reply_text(language, "repeat")
    else:
        say = reply_text(language, "ack")
    return TurnResult(matches=[_match_result(m) for m in matches], medicine_request=intents.medicine_request, say=say)


def process_utterance(
    db: DbSession,
    patient_session: PatientSession,
    text: str,
    source: str = "typed",
    english_gist: Optional[str] = None,
    in_consult: bool = False,
    commit: bool = True,
) -> TurnResult:
    """Record one patient utterance and the symptoms the lexicon finds in it.

    in_consult=True is used for answers to the doctor's questions: findings are still
    extracted, but "बस" does not end the visit.

    The line and its symptoms are saved in one transaction. commit=False leaves the commit to the caller, so several
    lines (and the visit joining the queue) are saved together, or not at all.
    """
    sid = patient_session.id
    assert sid is not None

    lang = patient_session.language
    norm, matches, intents = _analyse(text, lang)
    db.add(
        Utterance(
            session_id=sid,
            text_original=text,
            text_normalised=norm.normalised,
            source=source,
            english_gist=english_gist,
        )
    )
    if intents.medicine_request:
        patient_session.asked_for_medicine = True
        db.add(patient_session)

    for m in matches:
        details = extract_details(text, m.span, lang)
        db.add(
            Finding(
                session_id=sid,
                phrase_id=m.phrase_id,
                symptom_code=m.symptom_code,
                label_en=m.label_en,
                patient_words=m.patient_words,
                span_start=m.span[0],
                span_end=m.span[1],
                duration=details.duration,
                pattern=details.pattern,
                severity=details.severity,
                status="denied" if m.negated else ("ambiguous" if m.ambiguous else "confirmed"),
                verified=m.verified,
            )
        )
    if commit:
        db.commit()

    finished = False
    if intents.medicine_request:
        say = reply_text(lang, "medicine")
    elif intents.finish and not in_consult:
        mark_submitted(db, patient_session, commit=commit)
        finished = True
        say = reply_text(lang, "finish")
    elif intents.repeat:
        say = reply_text(lang, "repeat")
    else:
        say = reply_text(lang, "ack")

    return TurnResult(
        matches=[_match_result(m) for m in matches], medicine_request=intents.medicine_request, say=say, finished=finished
    )
