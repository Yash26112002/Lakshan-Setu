"""Rate limits kept in the database, so they hold across restarts and across several app processes.

Each limit is "no more than N events of one kind for one key in a window". Events are rows in `rate_events`.
Keys are short hashes, so the table holds no email addresses, IP addresses or other personal data.
`retry_after(...)` says how long to wait (None means "go ahead"); `record(...)` counts one event.
The client's address is `request.client.host`. Behind a reverse proxy either uvicorn is told to trust it
(FORWARDED_ALLOW_IPS) or, where the proxy sets a header with the visitor's address (Vercel), CLIENT_IP_HEADER names
that header. Otherwise every user shares the proxy's address and locks the others out.
"""
from __future__ import annotations

import hashlib
import ipaddress
import math
import random
from datetime import datetime, timedelta, timezone

from fastapi import Request
from sqlmodel import Session as DbSession, col, delete, select

from .config import get_settings
from .models import RateEvent

HOUR = timedelta(hours=1)
KEEP_FOR = timedelta(hours=24)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def client_ip(request: Request) -> str:
    """The visitor's address. By default the connection's. With CLIENT_IP_HEADER set, the first address in that header
    (only if it is a real address: anything else falls back to the connection's)."""
    header = get_settings().client_ip_header
    if header:
        first = request.headers.get(header, "").split(",")[0].strip()
        try:
            return str(ipaddress.ip_address(first))
        except ValueError:
            pass
    return (request.client.host if request.client else "unknown")[:45]


def hashed(*parts: object) -> str:
    """A short, fixed-length key for a limit. One-way, so the table cannot be read back into addresses."""
    return hashlib.sha256("|".join(str(p).lower() for p in parts).encode()).hexdigest()[:32]


def retry_after(db: DbSession, bucket: str, key: str, limit: int, window: timedelta) -> int | None:
    """Seconds until another event is allowed, or None if the limit has not been reached."""
    cutoff = _now() - window
    stamps = db.exec(
        select(RateEvent.created_at)
        .where(RateEvent.bucket == bucket, RateEvent.key == key, col(RateEvent.created_at) >= cutoff)
        .order_by(col(RateEvent.created_at))
    ).all()
    if len(stamps) < limit:
        return None
    # The count drops below the limit once this event ages out of the window.
    frees_up = _aware(stamps[len(stamps) - limit]) + window
    return max(1, math.ceil((frees_up - _now()).total_seconds()))


def record(db: DbSession, bucket: str, key: str) -> None:
    db.add(RateEvent(bucket=bucket, key=key, created_at=_now()))
    db.commit()
    if random.random() < 0.01:  # now and then, drop what is too old to matter
        purge_old(db)


def clear(db: DbSession, bucket: str, key: str) -> None:
    db.exec(delete(RateEvent).where(RateEvent.bucket == bucket, RateEvent.key == key))  # type: ignore[call-overload]
    db.commit()


def purge_old(db: DbSession) -> None:
    db.exec(delete(RateEvent).where(col(RateEvent.created_at) < _now() - KEEP_FOR))  # type: ignore[call-overload]
    db.commit()
