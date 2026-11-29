"""Every test runs with no Sarvam key, no real email, and a test database: never the one in .env.

The database is forced here, before the app is imported: in-memory SQLite, or the database in TEST_DATABASE_URL
(a throwaway local PostgreSQL; see docs/DECISIONS.md). A Supabase URL is refused outright.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import pytest

_TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip() or "sqlite:///:memory:"
if any(host in _TEST_DATABASE_URL.lower() for host in ("supabase.co", "supabase.com")):
    pytest.exit("Refusing to run the tests: the test database URL points at Supabase. Use a local database.", returncode=3)
os.environ["DATABASE_URL"] = _TEST_DATABASE_URL  # wins over whatever .env or the shell set

from app import email_codes  # noqa: E402  (must come after the database is forced)
from app.config import get_settings  # noqa: E402


_REAL_SEND = email_codes.send_code_email  # the real sender, kept before any test replaces it


@pytest.fixture()
def real_send_code_email():
    """The real send_code_email (the autouse fixture below swaps in a fake for the module attribute)."""
    return _REAL_SEND


@dataclass
class SentEmail:
    to: str
    code: str
    existing_account: bool


@pytest.fixture(autouse=True)
def _no_sarvam_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def sent_emails(monkeypatch: pytest.MonkeyPatch) -> list[SentEmail]:
    """No test sends a real email or touches var/secret_key: the sender is a fake that records what it was given."""
    for name in ("APP_ENV", "SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-used-by-the-test-suite-only")
    get_settings.cache_clear()
    email_codes.reset_ip_limits()
    sent: list[SentEmail] = []

    async def fake_send(to: str, code: str, existing_account: bool) -> None:
        sent.append(SentEmail(to, code, existing_account))

    monkeypatch.setattr(email_codes, "send_code_email", fake_send)
    return sent
