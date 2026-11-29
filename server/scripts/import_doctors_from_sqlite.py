#!/usr/bin/env python3
"""Copy doctor accounts from an old SQLite file into the current database (e.g. the new PostgreSQL one).

    python server/scripts/import_doctors_from_sqlite.py var/db.sqlite3
    docker compose exec app python scripts/import_doctors_from_sqlite.py var/db.sqlite3

Only doctor accounts move (name, email, password hash, clinic...), so doctors keep their sign-in. Doctors whose
email already exists in the target are skipped. Patient visits are not copied. Safe to run more than once.
Doctors have to sign in again afterwards: sign-in sessions are not copied.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

from app.db import create_db_and_tables, get_engine  # noqa: E402
from app.models import Doctor  # noqa: E402


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src_path = Path(sys.argv[1])
    if not src_path.exists():
        sys.exit(f"{src_path} not found")

    create_db_and_tables()
    source = create_engine(f"sqlite:///file:{src_path.resolve()}?mode=ro&uri=true")
    copied = skipped = 0
    with Session(source) as old, Session(get_engine()) as new:
        have = {d.email.lower() for d in new.exec(select(Doctor))}
        for d in old.exec(select(Doctor)):
            if d.email.lower() in have:
                skipped += 1
                print(f"skip   {d.email} (already there)")
                continue
            data = d.model_dump(exclude={"id"})
            new.add(Doctor(**data))
            copied += 1
            print(f"copied {d.email}")
        new.commit()
    print(f"{copied} copied, {skipped} skipped.")


if __name__ == "__main__":
    main()
