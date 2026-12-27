"""Sessions: cookie handling, token lifecycle and the current_user dependency."""

from __future__ import annotations

import datetime
import hashlib
import secrets
from typing import Iterator

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.config import load_settings
from app.constants import UserStatus, UserTier
from app.db.models import User, UserSession
from app.db.session import get_sessionmaker

# ---- Constants ---------------------------------------------------------------

SESSION_COOKIE_NAME = "stemspace_session"
SESSION_TTL = datetime.timedelta(days=7)

ACTIVE_STATUS = UserStatus.ACTIVE


# ---- DB dependency -----------------------------------------------------------


def get_db() -> Iterator[DbSession]:
    """Yield one request-scoped database session."""
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        session.close()


# ---- Session tokens ---------------------------------------------------------


def create_session_token() -> str:
    """Random 256-bit token; sent in the cookie, never stored."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """SHA-256 of the token; the only form kept in the database."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---- Cookie handling --------------------------------------------------------


def _cookie_secure() -> bool:
    """Secure cookie everywhere except local development (plain HTTP)."""
    return load_settings().app_env != "local"


def set_auth_cookie(response: Response, token: str) -> None:
    """Attach the session cookie: httpOnly, SameSite=Lax, path=/."""
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=_cookie_secure(),
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    """Remove the session cookie, with the flags it was set with."""
    response.delete_cookie(
        SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=_cookie_secure(),
    )


# ---- Internal helpers --------------------------------------------------------


def _error(status_code: int, code: str, message: str) -> HTTPException:
    """Error with a fixed code and message."""
    return HTTPException(
        status_code=status_code, detail={"error": code, "message": message}
    )


def _not_authenticated() -> HTTPException:
    return _error(401, "not_authenticated", "Sign in to continue.")


def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _as_utc(value: datetime.datetime) -> datetime.datetime:
    """Treat naive timestamps (SQLite in tests) as UTC."""
    return value if value.tzinfo else value.replace(tzinfo=datetime.timezone.utc)


def _lookup_session(db: DbSession, token: str) -> UserSession | None:
    """Find a live session by token hash. Expired rows are deleted on the spot."""
    session = db.scalars(
        select(UserSession).where(UserSession.token_hash == hash_session_token(token))
    ).first()
    if session is None:
        return None
    if _as_utc(session.expires_at) <= _now():
        db.delete(session)
        db.commit()
        return None
    return session


def _start_session(db: DbSession, user: User, response: Response) -> None:
    """Mint a session for ``user``, store only its hash, and set the cookie."""
    token = create_session_token()
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_session_token(token),
            expires_at=_now() + SESSION_TTL,
        )
    )
    db.commit()
    set_auth_cookie(response, token)


# ---- Permission guard --------------------------------------------------------


def current_user(
    request: Request, db: DbSession = Depends(get_db)
) -> User:
    """Permission guard: 401 without a valid session, 403 for a blocked or deleted user."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise _not_authenticated()

    session = _lookup_session(db, token)
    if session is None:
        raise _not_authenticated()

    user = db.get(User, session.user_id)
    if user is None:
        raise _not_authenticated()
    if user.status == UserStatus.BLOCKED:
        raise _error(403, "account_blocked", "החשבון שלך נחסם על ידי מנהל המערכת. לבירורים, פנה/י להנהלה.")
    if user.status != ACTIVE_STATUS:
        raise _error(403, "account_not_active", "This account is not active.")

    if user.tier == UserTier.PRO and user.subscription_expires_at:
        if _as_utc(user.subscription_expires_at) <= _now():
            user.tier = UserTier.FREE
            user.subscription_expires_at = None
            db.commit()

    return user
