"""Sign-up codes: make them, check them, rate-limit them, and email them.

Standard library only (smtplib, email, hmac). A code is 6 digits. Only an HMAC of it is stored.
With no SMTP_HOST, outside production, the code is written to the server log instead of emailed.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import html
import logging
import secrets
import smtplib
import ssl
import threading
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import parseaddr

from sqlalchemy import or_
from sqlmodel import Session as DbSession, col, select

from .config import get_settings, secret_key
from .models import EmailCode

log = logging.getLogger(__name__)
# Send results go to uvicorn's logger so they show up in `docker compose logs`. They never contain the code.
_send_log = logging.getLogger("uvicorn.error")

CODE_LIFETIME = timedelta(minutes=10)
RESEND_AFTER = 60  # seconds between two codes for one challenge
MAX_WRONG_GUESSES = 5
MAX_SENDS_PER_CHALLENGE = 5
MAX_CODES_PER_EMAIL_PER_HOUR = 5
MAX_CALLS_PER_IP_PER_HOUR = 20
WINDOW = timedelta(hours=1)
KEEP_ROWS_FOR = timedelta(hours=24)


class EmailSendError(Exception):
    """The email could not be sent (bad address, SMTP down, wrong login)."""


def now() -> datetime:
    return datetime.now(timezone.utc)


def aware(dt: datetime) -> datetime:
    """SQLite hands back naive UTC datetimes and PostgreSQL aware ones; treat both as UTC."""
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


# ── Codes ─────────────────────────────────────────────────────────────────────

def make_code() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def hash_code(challenge_id: str, code: str) -> str:
    return hmac.new(secret_key(), f"{challenge_id}:{code}".encode(), hashlib.sha256).hexdigest()


def code_matches(challenge_id: str, code: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_code(challenge_id, code), stored_hash)


def normalise_email(email: str) -> str:
    return email.strip().lower()


def mask_email(email: str) -> str:
    """d***@gmail.com"""
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}"


# ── Rate limits ───────────────────────────────────────────────────────────────

_ip_calls: dict[str, list[float]] = {}
_ip_lock = threading.Lock()


def reset_ip_limits() -> None:
    """For tests."""
    with _ip_lock:
        _ip_calls.clear()


def ip_limit_retry_after(ip: str) -> int | None:
    """Record one start/resend call from this IP. Returns None if allowed, else seconds to wait.
    In memory, so it is per process: good enough for a brake, not a guarantee."""
    cutoff = time.monotonic() - WINDOW.total_seconds()
    with _ip_lock:
        calls = [t for t in _ip_calls.get(ip, []) if t > cutoff]
        if len(calls) >= MAX_CALLS_PER_IP_PER_HOUR:
            _ip_calls[ip] = calls
            return max(1, int(calls[0] + WINDOW.total_seconds() - time.monotonic()) + 1)
        calls.append(time.monotonic())
        _ip_calls[ip] = calls
    return None


def email_limit_retry_after(db: DbSession, email: str) -> int | None:
    """At most 5 codes per hour to one address, across all its challenges (existing-account emails count).
    Returns None if another send is allowed, else seconds until it would be."""
    cutoff = now() - WINDOW
    rows = db.exec(
        select(EmailCode).where(
            EmailCode.email == email,
            EmailCode.purpose == "signup",
            or_(col(EmailCode.created_at) >= cutoff, col(EmailCode.last_sent_at) >= cutoff),
        )
    ).all()
    if sum(r.send_count for r in rows) < MAX_CODES_PER_EMAIL_PER_HOUR:
        return None
    oldest = min(aware(r.last_sent_at) for r in rows)
    return max(1, int((oldest + WINDOW - now()).total_seconds()) + 1)


def delete_old_codes(db: DbSession) -> None:
    for row in db.exec(select(EmailCode).where(col(EmailCode.created_at) < now() - KEEP_ROWS_FOR)).all():
        db.delete(row)
    db.commit()


# ── Email ─────────────────────────────────────────────────────────────────────

def build_message(to: str, code: str, existing_account: bool) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = get_settings().email_from
    msg["To"] = to
    if existing_account:
        msg["Subject"] = "Your Lakshan Setu account"
        text = (
            "Someone tried to create a Lakshan Setu account with this email, but you already have one. "
            "Sign in instead. If this was not you, you can ignore this email."
        )
        body = f"<p>{html.escape(text)}</p>"
    else:
        msg["Subject"] = f"{code} is your Lakshan Setu code"
        text = (
            f"Your code to create your Lakshan Setu doctor account is {code}. It expires in 10 minutes. "
            "If you did not ask for this, you can ignore this email."
        )
        body = (
            "<p>Your code to create your Lakshan Setu doctor account is:</p>"
            f'<p style="font-size:32px;font-weight:bold;letter-spacing:6px;margin:16px 0">{html.escape(code)}</p>'
            "<p>It expires in 10 minutes. If you did not ask for this, you can ignore this email.</p>"
        )
    msg.set_content(text)
    msg.add_alternative(f"<html><body>{body}</body></html>", subtype="html")
    return msg


def _send_smtp(msg: EmailMessage) -> None:
    s = get_settings()
    context = ssl.create_default_context()
    sender = parseaddr(s.email_from)[1] or s.email_from
    try:
        if s.smtp_security == "ssl":
            server: smtplib.SMTP = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=10, context=context)
        else:
            server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10)
        with server:
            if s.smtp_security != "ssl":
                server.starttls(context=context)
            if s.smtp_user:
                server.login(s.smtp_user, s.smtp_password)
            server.send_message(msg, from_addr=sender)
    except (smtplib.SMTPException, OSError, ssl.SSLError) as exc:
        # The exception text can name the server; it never contains the password or the code.
        _send_log.warning("Sign-up email to %s was NOT sent: %s", mask_email(str(msg["To"])), type(exc).__name__)
        raise EmailSendError(type(exc).__name__) from exc


async def send_code_email(to: str, code: str, existing_account: bool) -> None:
    """Email the code (or, for an address that already has an account, a "sign in instead" note).

    Without SMTP_HOST and outside production the code is logged instead. A code is never logged when SMTP is set
    or in production."""
    s = get_settings()
    if not s.email_enabled:
        if s.is_production:
            raise EmailSendError("email is not set up")
        if existing_account:
            log.warning("DEV ONLY - existing-account email for %s (no code, the address already has an account)", to)
        else:
            log.warning("DEV ONLY - email code for %s: %s", to, code)
        return
    await asyncio.to_thread(_send_smtp, build_message(to, code, existing_account))
    _send_log.info(
        "Sign-up email (%s) accepted by %s for %s",
        "existing-account notice" if existing_account else "code",
        s.smtp_host,
        mask_email(to),
    )
