"""
SQLite engine and session factory (file lives in ./var).
"""
from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from .config import get_settings

_engine = None
log = logging.getLogger(__name__)


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        if settings.database_url.startswith("sqlite:///") and ":memory:" not in settings.database_url:
            db_path = Path(settings.database_url.removeprefix("sqlite:///"))
            db_path.parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(
            settings.database_url,
            connect_args={"check_same_thread": False},
        )
    return _engine


def _add_missing_columns(engine) -> None:
    """Tiny forward-only migration: add columns that newer models define.

    SQLModel.create_all() never alters existing tables, so an older
    var/db.sqlite3 would otherwise crash after an upgrade.
    """
    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())
    with engine.begin() as conn:
        for table in SQLModel.metadata.sorted_tables:
            if table.name not in existing_tables:
                continue
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in have:
                    continue
                col_type = col.type.compile(dialect=engine.dialect)
                default = ""
                if col.default is not None and getattr(col.default, "is_scalar", False):
                    val = col.default.arg
                    if isinstance(val, bool):
                        default = f" DEFAULT {1 if val else 0}"
                    elif isinstance(val, (int, float)):
                        default = f" DEFAULT {val}"
                    elif isinstance(val, str):
                        safe = val.replace("'", "''")
                        default = f" DEFAULT '{safe}'"
                conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col_type}{default}'))
                log.info("Added column %s.%s", table.name, col.name)
        # Older builds used status "ready" for "waiting for the doctor".
        if "sessions" in existing_tables:
            conn.execute(text("UPDATE sessions SET status='waiting' WHERE status='ready'"))
            # Statuses that no longer exist (e.g. from older builds) fall back to intake.
            conn.execute(
                text("UPDATE sessions SET status='intake' WHERE status NOT IN ('intake','waiting','in_consult','done','seen')")
            )


def create_db_and_tables(engine=None) -> None:
    from . import models  # noqa: F401  (registers every table on the metadata)

    engine = engine or get_engine()
    SQLModel.metadata.create_all(engine)
    _add_missing_columns(engine)


def get_session():
    with Session(get_engine()) as session:
        yield session
