from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

SESSION_TTL = timedelta(days=1)
COOKIE_NAME = "sid"

_sessions: dict[str, tuple[str, datetime]] = {}


def create_session(user: str, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    token = secrets.token_urlsafe(32)
    _sessions[token] = (user, now + SESSION_TTL)
    return token


def user_for(token: str, now: datetime | None = None) -> str | None:
    now = now or datetime.now(timezone.utc)
    entry = _sessions.get(token)
    if entry is None or entry[1] <= now:
        return None
    return entry[0]
