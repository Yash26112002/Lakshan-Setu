#!/usr/bin/env python3
"""Seed three patients waiting for the doctor, for recording the demo.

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
from app.models import FollowUp  # noqa: E402
from app.models import Session as Visit  # noqa: E402
from app.pipeline.run import mark_submitted, process_follow_up_answer, process_utterance  # noqa: E402

# name, age, sex, what they said, how they answer the app's own follow-up (option code)
PATIENTS = [
    ("सुनीता", 38, "F", ["दो दिन से बदन टूट रया से", "ताप भी आवे से"], None),
    ("ओमप्रकाश", 61, "M", ["तीन दिन से माथा भन्नावे से"], "headache"),
    ("रमेश", 54, "M", ["आज सुबह से सीने में गैस का दर्द से"], "sweating"),
]


def main() -> None:
    create_db_and_tables()
    with Session(get_engine()) as db:
        for name, age, sex, lines, answer in PATIENTS:
            token = (db.exec(select(func.max(Visit.token_no))).one() or 0) + 1
            visit = Visit(token_no=token, name=name, age=age, sex=sex)
            db.add(visit)
            db.commit()
            db.refresh(visit)
            for line in lines:
                process_utterance(db, visit, line, source="typed")
            open_fu = db.exec(
                select(FollowUp).where(FollowUp.session_id == visit.id, FollowUp.answered_at.is_(None))  # type: ignore[union-attr]
            ).first()
            if open_fu and answer:
                process_follow_up_answer(db, visit, open_fu, code=answer)
            mark_submitted(db, visit)
            print(f"#{token} {name}: triage={visit.triage}")


if __name__ == "__main__":
    main()
