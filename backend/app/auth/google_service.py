"""Google sign-in rules: the state cookie, linking an identity to an account, and the session
(ADR 0016). Failure of any step is one `GoogleSignInError`; the router turns it into the same
redirect to `/sign-in?error=google`.
"""

import hmac
import logging
import secrets
import unicodedata
from dataclasses import dataclass

from fastapi import Request, Response
from fastapi.responses import RedirectResponse
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth import email_tokens, google, passwords, sessions
from app.auth.email_tokens import Purpose
from app.auth.google import GoogleIdentity, GoogleSignInError
from app.auth.models import Account, AccountIdentity, AccountSession
from app.auth.schemas import DISPLAY_NAME_MAX, Email
from app.core import clock
from app.core.settings import Settings

logger = logging.getLogger("tadrij.auth")

STATE_COOKIE = "tadrij_google_state"
STATE_COOKIE_PATH = "/api/auth/google"
PROVIDER = "google"
NEXT_MAX_LENGTH = 512
AFTER_NEW_ACCOUNT = "/onboarding"
AFTER_SIGN_IN = "/dashboard"
FAILURE_REDIRECT = "/sign-in?error=google"
_AUTH_PAGES = frozenset({"/sign-in", "/sign-up"})
_EMAIL = TypeAdapter(Email)


def safe_next(value: str | None) -> str | None:
    """`value` when it is a path inside this app, else None: the frontend's `safeNext` rule
    (no other host, scheme, backslash, control character or auth page)."""
    if not value or len(value) > NEXT_MAX_LENGTH:
        return None
    if not value.startswith("/") or value.startswith("//") or "\\" in value:
        return None
    if any(unicodedata.category(char) == "Cc" for char in value):
        return None
    pathname = value.split("?", 1)[0].split("#", 1)[0]
    return None if pathname.rstrip("/") in _AUTH_PAGES else value


def _clear_state_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        STATE_COOKIE,
        path=STATE_COOKIE_PATH,
        samesite="lax",
        httponly=True,
        secure=sessions.secure(settings),
    )


def start(settings: Settings, next_path: str | None) -> RedirectResponse:
    """Redirect to Google with a short-lived signed HttpOnly cookie holding the state, the
    nonce and the safe `next`."""
    state, nonce = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    payload = {"s": state, "n": nonce, "x": safe_next(next_path) or ""}
    response = RedirectResponse(google.authorization_url(settings, state, nonce), status_code=302)
    response.set_cookie(
        STATE_COOKIE,
        email_tokens.issue(settings.secret_key, Purpose.google_state, payload),
        max_age=int(email_tokens.GOOGLE_STATE_LIFETIME.total_seconds()),
        path=STATE_COOKIE_PATH,
        samesite="lax",
        httponly=True,
        secure=sessions.secure(settings),
    )
    return response


def _display_name(identity: GoogleIdentity, email: str) -> str:
    """Google's name without control characters, trimmed and cut to 80; the address's local
    part when nothing visible is left."""
    cleaned = "".join(c for c in identity.name if unicodedata.category(c) != "Cc").strip()
    visible = any(unicodedata.category(c) not in {"Cf", "Zs", "Zl", "Zp"} for c in cleaned)
    return (cleaned if visible else email.split("@", 1)[0])[:DISPLAY_NAME_MAX].strip()


def _unusable_password_hash() -> str:
    """An argon2id hash of random bytes nobody knows: the account has no password to type."""
    return passwords.hash_password(secrets.token_urlsafe(32))


def _link(db: Session, account_id: int, subject: str) -> None:
    db.execute(
        insert(AccountIdentity)
        .values(provider=PROVIDER, subject=subject, account_id=account_id, created_at=clock.now())
        .on_conflict_do_nothing(constraint="uq_account_identity_provider_subject")
    )


def _create_account(db: Session, identity: GoogleIdentity, email: str) -> Account:
    """A new verified account with an unusable password; GoogleSignInError if one with this
    email appeared meanwhile."""
    now = clock.now()
    statement = (
        insert(Account)
        .values(
            email=email,
            display_name=_display_name(identity, email),
            password_hash=_unusable_password_hash(),
            created_at=now,
            email_verified_at=now,
        )
        .on_conflict_do_nothing(constraint="uq_account_email")
        .returning(Account)
    )
    account = db.scalars(statement).one_or_none()
    if account is None:
        raise GoogleSignInError("AccountRace")
    return account


def _take_over_unverified(db: Session, account: Account) -> None:
    """An unverified account with this email may be someone else's pre-registration: its
    password is replaced by an unusable one, its sessions end, and it counts as verified."""
    account.password_hash = _unusable_password_hash()
    account.email_verified_at = clock.now()
    db.execute(delete(AccountSession).where(AccountSession.account_id == account.id))
    logger.info("auth.google outcome=took_over_unverified account_id=%s", account.id)


@dataclass(frozen=True)
class Resolved:
    """The account a Google identity signs in as, and whether it was just created."""

    account: Account
    created: bool


def resolve_account(db: Session, identity: GoogleIdentity) -> Resolved:
    """The account for a verified Google identity: the linked one, else the one with the same
    email (linked now), else a new one. Raises GoogleSignInError for an unusable email."""
    linked = db.scalars(
        select(Account)
        .join(AccountIdentity, AccountIdentity.account_id == Account.id)
        .where(AccountIdentity.provider == PROVIDER, AccountIdentity.subject == identity.subject)
    ).one_or_none()
    if linked is not None:
        return Resolved(linked, created=False)
    try:
        email = _EMAIL.validate_python(identity.email)
    except ValidationError:
        raise GoogleSignInError("InvalidEmail") from None
    existing = db.scalars(select(Account).where(Account.email == email)).one_or_none()
    if existing is not None:
        if existing.email_verified_at is None:
            _take_over_unverified(db, existing)
        _link(db, existing.id, identity.subject)
        return Resolved(existing, created=False)
    created = _create_account(db, identity, email)
    _link(db, created.id, identity.subject)
    return Resolved(created, created=True)


@dataclass(frozen=True)
class StateCookie:
    """What the signed state cookie carries: state, nonce and the safe `next` ("" for none)."""

    state: str
    nonce: str
    next_path: str


def _read_state_cookie(request: Request, settings: Settings) -> StateCookie:
    """The request's state cookie; GoogleSignInError when missing, forged, expired or odd."""
    payload = email_tokens.read(
        settings.secret_key, Purpose.google_state, request.cookies.get(STATE_COOKIE, "")
    )
    values = [None if payload is None else payload.get(key) for key in ("s", "n", "x")]
    state, nonce, next_path = values
    if not (isinstance(state, str) and isinstance(nonce, str) and isinstance(next_path, str)):
        raise GoogleSignInError("MissingState")
    return StateCookie(state, nonce, next_path)


def finish(
    db: Session, request: Request, settings: Settings, code: str | None, state: str | None
) -> RedirectResponse:
    """Complete the sign-in: check the state cookie, exchange the code, resolve the account,
    start the session and redirect to `next` (or onboarding for a new account, else the
    dashboard). Raises GoogleSignInError on any failure."""
    cookie = _read_state_cookie(request, settings)
    if not code or not state or not hmac.compare_digest(state.encode(), cookie.state.encode()):
        raise GoogleSignInError("StateMismatch")
    identity = google.fetch_identity(settings, code, cookie.nonce)
    if not identity.email_verified:
        raise GoogleSignInError("EmailNotVerified")
    resolved = resolve_account(db, identity)
    arrival = AFTER_NEW_ACCOUNT if resolved.created else AFTER_SIGN_IN
    response = RedirectResponse(safe_next(cookie.next_path) or arrival, status_code=302)
    sessions.end_expired(db, resolved.account.id)
    sessions.start(db, resolved.account.id, request, response, settings)
    _clear_state_cookie(response, settings)
    logger.info("auth.google outcome=succeeded account_id=%s", resolved.account.id)
    return response


def failure(settings: Settings, reason: str) -> RedirectResponse:
    """The generic failed-sign-in redirect; only the failure type is logged."""
    logger.info("auth.google outcome=failed reason=%s", reason)
    response = RedirectResponse(FAILURE_REDIRECT, status_code=302)
    _clear_state_cookie(response, settings)
    return response
