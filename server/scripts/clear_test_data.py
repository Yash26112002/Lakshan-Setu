#!/usr/bin/env python3
"""Delete every patient visit (and what hangs off it) so the queue starts empty.

    python server/scripts/clear_test_data.py          # shows what would be deleted, changes nothing
    python server/scripts/clear_test_data.py --yes    # deletes it

Kept: doctor accounts and their sign-ins (so doctors stay signed in). Deleted: visits, what patients said,
findings, questions, prescriptions, and the follow-up/alert rows older builds left behind. Token numbers start again from 1.

With SQLite the database file is copied next to itself first (var/db.sqlite3.backup-<time>), so this can be
undone by copying it back. With PostgreSQL take a dump first (docker compose exec db pg_dump -U lakshan lakshan).
Inside Docker:  docker compose exec app python scripts/clear_test_data.py --yes
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, inspect, select, text  # noqa: E402
from sqlmodel import SQLModel  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import create_db_and_tables, get_engine  # noqa: E402

KEEP = {"doctors", "auth_tokens"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true", help="really delete (without it nothing changes)")
    args = ap.parse_args()

    create_db_and_tables()
    engine = get_engine()
    # Children before parents.
    tables = [t for t in reversed(SQLModel.metadata.sorted_tables) if t.name not in KEEP]

    # Tables left behind by older builds (no model any more) still hold rows tied to visits: clear them too.
    known = {t.name for t in SQLModel.metadata.sorted_tables}
    legacy = sorted(set(inspect(engine).get_table_names()) - known - KEEP)

    with engine.connect() as conn:
        counts = {t.name: conn.execute(select(func.count()).select_from(t)).scalar_one() for t in tables}
        for name in legacy:
            counts[name] = conn.execute(text(f'SELECT COUNT(*) FROM "{name}"')).scalar_one()
    for name, n in counts.items():
        print(f"{name:20} {n:>6} rows")
    total = sum(counts.values())
    print(f"kept: {', '.join(sorted(KEEP))}")
    if not total:
        print("nothing to delete.")
        return
    if not args.yes:
        print(f"\n{total} rows would be deleted. Run again with --yes to do it.")
        return

    url = get_settings().database_url
    if url.startswith("sqlite:///") and ":memory:" not in url:
        db = Path(url.removeprefix("sqlite:///"))
        backup = db.with_name(f"{db.name}.backup-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(db, backup)
        print(f"backup: {backup}")

    with engine.begin() as conn:
        for t in tables:
            conn.execute(delete(t))
        for name in legacy:
            conn.execute(text(f'DELETE FROM "{name}"'))
    print(f"deleted {total} rows.")


if __name__ == "__main__":
    main()
