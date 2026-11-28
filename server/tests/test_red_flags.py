"""Tests for red-flag rules and full pipeline orchestration (steps 4-8)."""
from __future__ import annotations

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.models import FollowUp, Session as PatientSession
from app.pipeline.intents import detect_intents
from app.pipeline.run import process_follow_up_answer, process_utterance
from app.pipeline.summary import build_history


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def _new_patient(db: Session, name: str = "रामेश") -> PatientSession:
    ps = PatientSession(token_no=1, name=name, age=54, sex="M")
    db.add(ps)
    db.commit()
    db.refresh(ps)
    return ps


def test_chest_pain_alone_sets_amber_and_asks_followup(db_session: Session) -> None:
    ps = _new_patient(db_session)
    res = process_utterance(db_session, ps, "सीने में गैस का दर्द है आज सुबह से")
    assert res.triage == "amber"
    assert res.alert is None
    assert res.follow_up is not None
    assert "पसीना" in res.follow_up.question_hi


def test_chest_pain_with_sweating_raises_red_alert(db_session: Session) -> None:
    ps = _new_patient(db_session)
    res1 = process_utterance(db_session, ps, "सीने में गैस का दर्द है")
    assert res1.triage == "amber"
    assert res1.follow_up is not None

    fu = db_session.get(FollowUp, res1.follow_up.id)
    assert fu is not None

    res2 = process_follow_up_answer(db_session, ps, fu, text="हाँ, पसीना आता है")
    assert res2.triage == "red"
    assert res2.alert is not None
    assert res2.alert["level"] == "red"
    assert "तुरंत डॉक्टर" in res2.say_hi

    history = build_history(db_session, ps)
    assert len(history.alerts) == 1
    assert "Chest pain" in history.chief_complaint_en


def test_medicine_request_intent_and_reply(db_session: Session) -> None:
    ps = _new_patient(db_session)
    intents = detect_intents("किमें दवा बता दो")
    assert intents.medicine_request is True

    res = process_utterance(db_session, ps, "किमें दवा बता दो")
    assert res.medicine_request is True
    assert "डॉक्टर साहब ही बताएंगे" in res.say_hi
    assert ps.asked_for_medicine is True


def test_max_two_followups_per_session(db_session: Session) -> None:
    ps = _new_patient(db_session)
    r1 = process_utterance(db_session, ps, "जी उचटता है")
    assert r1.follow_up is not None
    r2 = process_utterance(db_session, ps, "कदे माथा भन्ना आवे से")
    assert r2.follow_up is not None
    r3 = process_utterance(db_session, ps, "चक्कर आवे से")
    assert r3.follow_up is None


def test_not_understood_keeps_three_plus_unmatched_words(db_session: Session) -> None:
    ps = _new_patient(db_session)
    process_utterance(db_session, ps, "ताप आवे से और खेत में काम करते थकान लग गई")
    history = build_history(db_session, ps)
    assert len(history.findings) == 1
    assert len(history.not_understood) >= 1
