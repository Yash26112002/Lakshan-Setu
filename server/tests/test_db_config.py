"""DATABASE_URL picks the engine: SQLite by default, PostgreSQL (psycopg 3) when told."""
from __future__ import annotations

import pytest

from app import db
from app.config import get_settings


@pytest.fixture(autouse=True)
def _fresh_engine(monkeypatch: pytest.MonkeyPatch):
    """get_engine() caches its engine; give each test a clean one and put the cache back afterwards."""
    saved = db._engine
    db._engine = None
    get_settings.cache_clear()
    yield monkeypatch
    db._engine = saved
    get_settings.cache_clear()


@pytest.mark.parametrize(
    "given, expected",
    [
        ("postgres://u:p@host:5432/d", "postgresql+psycopg://u:p@host:5432/d"),
        ("postgresql://u:p@host/d?sslmode=require", "postgresql+psycopg://u:p@host/d?sslmode=require"),
        ("postgresql+psycopg://u:p@host/d?sslmode=require", "postgresql+psycopg://u:p@host/d?sslmode=require"),
        ("sqlite:///./var/db.sqlite3", "sqlite:///./var/db.sqlite3"),
    ],
)
def test_normalise_url(given: str, expected: str) -> None:
    assert db.normalise_url(given) == expected


def test_empty_database_url_means_the_default(_fresh_engine: pytest.MonkeyPatch) -> None:
    _fresh_engine.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    assert get_settings().database_url == "sqlite:///./var/db.sqlite3"
    _fresh_engine.setenv("DATABASE_URL", "   ")
    get_settings.cache_clear()
    assert get_settings().database_url == "sqlite:///./var/db.sqlite3"


@pytest.mark.parametrize(
    "given, expected",
    [
        # A hosted database with no sslmode gets sslmode=require.
        (
            "postgresql://u:p@aws-1-ap-south-1.pooler.supabase.com:5432/postgres",
            "postgresql+psycopg://u:p@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?sslmode=require",
        ),
        ("postgres://u:p@db.example.com/d?connect_timeout=5", "postgresql+psycopg://u:p@db.example.com/d?connect_timeout=5&sslmode=require"),
        # An explicit choice is respected.
        ("postgresql://u:p@db.example.com/d?sslmode=disable", "postgresql+psycopg://u:p@db.example.com/d?sslmode=disable"),
        # Local databases are left alone: localhost, a compose service name, a private address, Docker's host alias.
        ("postgresql+psycopg://u:p@localhost:5432/d", "postgresql+psycopg://u:p@localhost:5432/d"),
        ("postgresql+psycopg://u:p@127.0.0.1/d", "postgresql+psycopg://u:p@127.0.0.1/d"),
        ("postgresql+psycopg://u:p@db:5432/d", "postgresql+psycopg://u:p@db:5432/d"),
        ("postgresql+psycopg://u:p@192.168.1.20/d", "postgresql+psycopg://u:p@192.168.1.20/d"),
        ("postgresql+psycopg://u:p@host.docker.internal/d", "postgresql+psycopg://u:p@host.docker.internal/d"),
    ],
)
def test_ssl_is_required_only_for_hosted_databases(given: str, expected: str) -> None:
    assert db.normalise_url(given) == expected


@pytest.fixture()
def _connect_args(monkeypatch: pytest.MonkeyPatch) -> dict:
    """Remember the connect_args get_engine() hands to create_engine (SQLAlchemy keeps them out of engine.url)."""
    seen: dict = {}
    real = db.create_engine

    def recording(url, **kwargs):
        seen["last"] = kwargs.get("connect_args", {})
        return real(url, **kwargs)

    monkeypatch.setattr(db, "create_engine", recording)
    return seen


def test_postgres_engine_settings(_fresh_engine: pytest.MonkeyPatch, _connect_args: dict) -> None:
    _fresh_engine.setenv("DATABASE_URL", "postgres://u:secret@aws-1-ap-south-1.pooler.supabase.com:5432/postgres")
    get_settings.cache_clear()
    engine = db.get_engine()  # creating the engine does not connect
    assert engine.dialect.name == "postgresql" and engine.dialect.driver == "psycopg"
    assert engine.url.query.get("sslmode") == "require"  # added, and it reaches the driver
    assert engine.pool._pre_ping is True
    assert engine.pool._recycle == 300
    assert (engine.pool.size(), engine.pool._max_overflow) == (3, 2)  # at most 5 connections per process
    assert "prepare_threshold" not in _connect_args["last"]  # the session pooler (5432) needs nothing extra
    assert _connect_args["last"]["connect_timeout"] == 10


def test_transaction_pooler_turns_off_prepared_statements(_fresh_engine: pytest.MonkeyPatch, _connect_args: dict) -> None:
    _fresh_engine.setenv("DATABASE_URL", "postgresql://u:secret@aws-1-ap-south-1.pooler.supabase.com:6543/postgres")
    get_settings.cache_clear()
    db.get_engine()
    assert _connect_args["last"]["prepare_threshold"] is None
    assert _connect_args["last"]["connect_timeout"] == 10


def test_startup_line_has_no_password(_fresh_engine: pytest.MonkeyPatch) -> None:
    _fresh_engine.setenv("DATABASE_URL", "postgresql://someuser:hunter2@aws-1-ap-south-1.pooler.supabase.com:5432/postgres")
    get_settings.cache_clear()
    line = db.describe_database(db.get_engine())
    assert line == "Database: postgresql on aws-1-ap-south-1.pooler.supabase.com/postgres"
    assert "hunter2" not in line and "someuser" not in line


def test_unreachable_database_stops_startup_with_a_clear_message(
    _fresh_engine: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Nothing listens on port 1: the connection is refused at once. No retry delay in the test.
    _fresh_engine.setenv("DATABASE_URL", "postgresql://someuser:hunter2@127.0.0.1:1/postgres")
    get_settings.cache_clear()
    with caplog.at_level("INFO", logger="uvicorn.error"):
        with pytest.raises(RuntimeError, match="Could not connect to the database") as exc:
            db.wait_for_database(db.get_engine(), attempts=2, delay=0)
    shown = caplog.text + str(exc.value)
    assert "Check DATABASE_URL in .env (use the Session pooler string)" in shown
    assert "hunter2" not in shown and "someuser" not in shown and "127.0.0.1" not in shown


def test_sqlite_engine_is_the_default(_fresh_engine: pytest.MonkeyPatch, tmp_path) -> None:
    _fresh_engine.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/x/db.sqlite3")
    get_settings.cache_clear()
    engine = db.get_engine()
    assert engine.dialect.name == "sqlite"
    assert (tmp_path / "x").is_dir()  # the folder is made for you
