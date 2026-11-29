"""
Database engine and session factory.

DATABASE_URL picks the database. Unset or empty, it is a SQLite file in ./var (local runs and tests).
The Docker setup reads it from .env at run time (it is never baked into the image), for example the
Supabase Session pooler:
    postgresql+psycopg://<user>:<password>@<host>:5432/postgres
The password is never logged: startup logs only "Database: postgresql on <host>/<name>".

Connections: each app process keeps at most 3 + 2 = 5 open, so total connections = uvicorn workers x 5.
(A free Supabase project allows about 60 in all.)
"""
from __future__ import annotations

import ipaddress
import logging
import time
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlmodel import Session, SQLModel, create_engine

from .config import get_settings

_engine = None
log = logging.getLogger(__name__)
# Startup messages go to uvicorn's own logger so they show up in `docker compose logs`.
_startup_log = logging.getLogger("uvicorn.error")

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal", "host.containers.internal"}


def _is_local_host(host: str | None) -> bool:
    """localhost, a compose service name ("db", no dots), a private address: a database on this machine or network
    that we do not insist on encrypting. Anything else is a hosted database."""
    if not host:
        return True  # a unix socket
    h = host.lower()
    if h in _LOCAL_HOSTS or h.endswith((".local", ".internal")):
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_private
    except ValueError:
        return "." not in h


def normalise_url(url: str) -> str:
    """Hosting services hand out "postgres://..." or "postgresql://..."; use the psycopg 3 driver we install.
    Options after the "?" are kept, so postgresql+psycopg://user:pw@host/db?sslmode=require works as written.
    A hosted (non-local) Postgres with no sslmode gets sslmode=require added."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url.removeprefix(prefix)
            break
    if url.startswith("postgresql"):
        parsed = make_url(url)
        if "sslmode" not in parsed.query and not _is_local_host(parsed.host):
            url += ("&" if "?" in url else "?") + "sslmode=require"
    return url


def get_engine():
    global _engine
    if _engine is None:
        url = normalise_url(get_settings().database_url)
        if url.startswith("sqlite"):
            if url.startswith("sqlite:///") and ":memory:" not in url:
                Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
            _engine = create_engine(url, connect_args={"check_same_thread": False})
        else:
            connect_args: dict = {"connect_timeout": 10}
            if make_url(url).port == 6543:
                # Supabase's transaction pooler (port 6543) cannot do prepared statements. The session pooler on
                # 5432 needs nothing extra.
                connect_args["prepare_threshold"] = None
            _engine = create_engine(
                url,
                pool_pre_ping=True,  # a connection the database closed while we were idle is replaced quietly
                pool_recycle=300,  # hosted databases and their proxies drop idle connections
                pool_size=get_settings().db_pool_size,  # small on purpose: a free Supabase plan allows about 60 in total
                max_overflow=get_settings().db_max_overflow,
                connect_args=connect_args,
            )
    return _engine


def describe_database(engine) -> str:
    """One line for the startup log. Never contains the password (or the user name)."""
    u = engine.url
    if u.get_backend_name() == "sqlite":
        return f"Database: sqlite on {u.database or ':memory:'}"
    return f"Database: {u.get_backend_name()} on {u.host}{':' + str(u.port) if u.port not in (None, 5432) else ''}/{u.database}"


def wait_for_database(engine, attempts: int = 5, delay: float = 2.0) -> None:
    """Check the database answers before serving. A database that is still starting (the local container) gets a
    few seconds. If it never answers, say so clearly, without the URL or the driver's message, and stop."""
    for attempt in range(1, attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as exc:  # noqa: BLE001 - the message can name the host and user, so only the type is logged
            if attempt < attempts:
                _startup_log.warning("Database not ready yet (%s). Trying again in %.0f s.", type(exc).__name__, delay)
                time.sleep(delay)
    _startup_log.error(
        "Could not connect to the database. Check DATABASE_URL in .env (use the Session pooler string)."
    )
    raise RuntimeError("Could not connect to the database.") from None


def _add_missing_columns(engine) -> None:
    """Tiny forward-only migration: add columns that newer models define.

    SQLModel.create_all() never alters existing tables, so an older
    database would otherwise crash after an upgrade.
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
                        default = f" DEFAULT {'TRUE' if val else 'FALSE'}"  # SQLite 3.23+ and PostgreSQL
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


def harden_postgres(engine) -> None:
    """PostgreSQL only: switch on row level security for every table and take public access away.

    Hosts like Supabase put every table in `public` behind a web API that the public `anon` key can call, and they
    grant that role full access to new tables. With row level security on and no policy, `anon` and `authenticated`
    can read and write nothing. This app connects as the table owner, which row level security does not apply to,
    so it is unaffected. Safe to run on every start; a table added later is covered next start."""
    if engine.dialect.name != "postgresql":
        return
    tables = [t.name for t in SQLModel.metadata.sorted_tables]
    try:
        with engine.begin() as conn:
            for name in tables:
                conn.execute(text(f'ALTER TABLE "{name}" ENABLE ROW LEVEL SECURITY'))
            roles = [r for (r,) in conn.execute(text("SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')"))]
            for role in roles:  # names come from the catalogue above, not from outside
                conn.execute(text(f'REVOKE ALL ON ALL TABLES IN SCHEMA public FROM "{role}"'))
                conn.execute(text(f'REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM "{role}"'))
                conn.execute(text(f'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM "{role}"'))
    except Exception as exc:  # noqa: BLE001 - the message can name the host and user, so only the type is logged
        _startup_log.warning(
            "Could not turn on row level security (%s). Do it by hand: see docs/DECISIONS.md, 'Database exposure'.",
            type(exc).__name__,
        )


def create_db_and_tables(engine=None) -> None:
    from . import models  # noqa: F401  (registers every table on the metadata)

    engine = engine or get_engine()
    SQLModel.metadata.create_all(engine)
    _add_missing_columns(engine)
    harden_postgres(engine)


def get_session():
    with Session(get_engine()) as session:
        yield session
