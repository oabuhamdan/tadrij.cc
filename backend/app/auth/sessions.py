"""Server-side sessions behind the `masar_session` cookie (ADR 0006).

The cookie holds 32 random url-safe bytes; the `account_session` row holds only their SHA-256.
A session lives 30 days from its creation on the app clock and does not slide.
"""

import hashlib
import re
import secrets
from datetime import timedelta

from fastapi import Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.auth.models import Account, AccountSession
from app.core import clock, csrf
from app.core.settings import Settings

COOKIE_NAME = csrf.SESSION_COOKIE_NAME
LIFETIME = timedelta(days=30)
TOKEN_BYTES = 32
# Anything else in the cookie is garbage and reads as a visitor without touching the database.
_WELL_FORMED_TOKEN = re.compile(r"[A-Za-z0-9_-]{1,128}")


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _cookie_token(request: Request) -> str | None:
    """The request's session token when it is well formed, else None."""
    token = request.cookies.get(COOKIE_NAME, "")
    return token if _WELL_FORMED_TOKEN.fullmatch(token) else None


def _forget(db: Session, request: Request) -> None:
    """Delete the row of the session the request's cookie names, if any."""
    token = _cookie_token(request)
    if token is not None:
        db.execute(delete(AccountSession).where(AccountSession.token_hash == _token_hash(token)))


def end(db: Session, request: Request, response: Response) -> None:
    """Sign the browser out: delete its session row, if any, and clear the cookie with the
    attributes it was set with (`Max-Age=0`); the CSRF token is replaced by a signed-out one."""
    _forget(db, request)
    settings: Settings = request.app.state.settings
    response.delete_cookie(
        COOKIE_NAME, path="/", samesite="lax", httponly=True, secure=_secure(settings)
    )
    csrf.reissue_token(response, settings, None)


def end_expired(db: Session, account_id: int) -> None:
    """Delete the account's sessions that have expired (at or before now), so they do not
    pile up; called on every sign-in."""
    db.execute(
        delete(AccountSession)
        .where(AccountSession.account_id == account_id)
        .where(AccountSession.expires_at <= clock.now())
    )


def _secure(settings: Settings) -> bool:
    """`Secure` everywhere except local development over plain http."""
    return settings.masar_env != "development"


def start(
    db: Session, account_id: int, request: Request, response: Response, settings: Settings
) -> None:
    """Sign the browser in as `account_id`: end the session its cookie named, if any, then a
    new token, its row, and the cookie (a token from before signing in never survives it),
    plus a CSRF token bound to the new session (SEC-02)."""
    _forget(db, request)
    token = secrets.token_urlsafe(TOKEN_BYTES)
    now = clock.now()
    db.add(
        AccountSession(
            token_hash=_token_hash(token),
            account_id=account_id,
            created_at=now,
            expires_at=now + LIFETIME,
        )
    )
    db.flush()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(LIFETIME.total_seconds()),
        path="/",
        samesite="lax",
        httponly=True,
        secure=_secure(settings),
    )
    csrf.reissue_token(response, settings, token)


def account_for(db: Session, request: Request) -> Account | None:
    """The account the request's cookie belongs to, with its roles, in one query; None when
    the cookie is missing, malformed, unknown or expired (`expires_at` at or before now)."""
    token = _cookie_token(request)
    if token is None:
        return None
    statement = (
        select(Account)
        .options(joinedload(Account.role_grants))
        .join(AccountSession, AccountSession.account_id == Account.id)
        .where(AccountSession.token_hash == _token_hash(token))
        .where(AccountSession.expires_at > clock.now())
    )
    return db.scalars(statement).unique().one_or_none()
