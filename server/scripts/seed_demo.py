#!/usr/bin/env python3
"""Seed four patients waiting for the doctor (Hindi, Haryanvi, Punjabi, Marathi), for recording the demo.

Usage (from repo root):
    python server/scripts/seed_demo.py
or inside Docker:
    docker compose exec app python scripts/seed_demo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlmodel import Session, func, select  # noqa: E402

from app.db import create_db_and_tables, get_engine  # noqa: E402
from app.models import Session as Visit  # noqa: E402
from app.pipeline.run import mark_submitted, process_utterance  # noqa: E402

# name, age, sex, language, [(what they said, English gist)]. First-person, as patients speak.
# The Haryanvi, Punjabi and Marathi lines were written by an AI, not by native speakers (TODO verify).
PATIENTS = [
    (
        "सुनीता",
        38,
        "F",
        "hi",
        [
            ("दो दिन से मेरा सिर दर्द कर रहा है और बहुत कमज़ोरी लगती है", "My head has been hurting for two days and I feel very weak"),
            ("भूख नहीं लगती और कल रात से उल्टी भी हो रही है", "I have no appetite and I have also been vomiting since last night"),
            ("बुखार नहीं है", "I do not have fever"),
        ],
    ),
    (
        "ओमप्रकाश",
        61,
        "M",
        "hr",
        [
            ("तीन दिन तै माथा भन्नावे सै और कदे कदे चक्कर आवे सै", "My head has been buzzing for three days and sometimes I feel dizzy"),
            ("जी उचटता पड़ा है, खाणे का मन कोनी करता", "I feel uneasy and have no wish to eat"),
            ("म्हारी छाती में घणा दर्द कोनी सै", "I do not have much pain in my chest"),
        ],
    ),
    (
        "ਗੁਰਪ੍ਰੀਤ",
        45,
        "M",
        "pa",
        [
            ("ਮੇਰੇ ਸਿਰ ਵਿੱਚ ਬਹੁਤ ਦਰਦ ਹੈ, ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ", "I have had a bad pain in my head for three days"),
            ("ਮੈਨੂੰ ਚੱਕਰ ਆਉਂਦੇ ਹਨ ਅਤੇ ਭੁੱਖ ਨਹੀਂ ਲੱਗਦੀ", "I feel dizzy and I have no appetite"),
            ("ਮੈਨੂੰ ਬੁਖ਼ਾਰ ਨਹੀਂ ਹੈ", "I do not have fever"),
        ],
    ),
    (
        "सुनील",
        52,
        "M",
        "mr",
        [
            ("मला तीन दिवसांपासून डोके खूप दुखत आहे", "I have had a bad headache for three days"),
            ("मला चक्कर येते आणि भूक लागत नाही", "I feel dizzy and I have no appetite"),
            ("मला ताप नाही", "I do not have fever"),
        ],
    ),
]


def main() -> None:
    create_db_and_tables()
    with Session(get_engine()) as db:
        for name, age, sex, language, lines in PATIENTS:
            token = (db.exec(select(func.max(Visit.token_no))).one() or 0) + 1
            visit = Visit(token_no=token, name=name, age=age, sex=sex, language=language)
            db.add(visit)
            db.commit()
            db.refresh(visit)
            for text, gist in lines:
                process_utterance(db, visit, text, source="typed", english_gist=gist)
            mark_submitted(db, visit)
            print(f"#{token} {name} ({language})")


if __name__ == "__main__":
    main()
