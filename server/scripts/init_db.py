#!/usr/bin/env python3
"""Set the database up once: create the tables, add any newer columns, turn on row level security (PostgreSQL),
and remove expired or old-format sign-in tokens. Safe to run again at any time.

    python scripts/init_db.py             # reads DATABASE_URL like the app does
    docker compose exec app python scripts/init_db.py

The app does the same at every start unless SKIP_DB_INIT=1, which is how you run it on a serverless host (where every
request may start a new instance): run this once per deploy, and set SKIP_DB_INIT=1 for the app.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlmodel import Session  # noqa: E402

from app.auth import purge_stale_tokens  # noqa: E402
from app.db import create_db_and_tables, describe_database, get_engine, wait_for_database  # noqa: E402


def main() -> None:
    engine = get_engine()
    print(describe_database(engine))
    wait_for_database(engine)
    create_db_and_tables(engine)
    with Session(engine) as db:
        removed = purge_stale_tokens(db)
    print(f"Database is ready. Removed {removed} expired or old-format sign-in tokens.")


if __name__ == "__main__":
    main()
