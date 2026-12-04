"""Account rules: creating an account, signing in and out, and who the shell's viewer is
(spec features 1 `sign-up` and 2 `sign-in`)."""

import logging
from collections.abc import Callable
from typing import NoReturn

from fastapi import Request, Response
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.auth import passwords, sessions
from app.auth.models import Account, AccountRole
from app.auth.schemas import Role, SignInForm, SignUpForm
from app.core import clock
from app.core.errors import ApiError
from app.core.rate_limit import client_address, enforce_limit
from app.core.settings import Settings
from app.roadmaps import ownership
from app.site.schemas import Panel, Viewer

logger = logging.getLogger("tadrij.auth")


def panels_for(account: Account, owns_path: bool) -> list[Panel]:
    """The panels the account may open (design note `s_panels`): student for every account,
    owner when it owns a path (`roadmaps.ownership`, ADR 0006), admin with the `admin` role."""
    panels = [Panel.student]
    if owns_path:
        panels.append(Panel.owner)
    if Role.admin in account.roles:
        panels.append(Panel.admin)
    return panels


def _viewer(db: Session, account: Account) -> Viewer:
    return Viewer(
        display_name=account.display_name,
        panels=panels_for(account, ownership.owns_any_path(db, account.id)),
        email_verified=account.email_verified_at is not None,
    )


def create_account(db: Session, form: SignUpForm, verified: bool = True) -> Account | None:
    """Insert the account and return it; None when the email is taken.

    `verified` stamps `email_verified_at` now: seeds and `create_admin` keep the default,
    public sign-up passes False and mails a confirmation link instead (ADR 0016).

    `ON CONFLICT DO NOTHING` on `uq_account_email` makes two racing sign-ups with one email
    give one account and one 409, never a 500.
    """
    statement = (
        insert(Account)
        .values(
            email=form.email,
            display_name=form.display_name,
            password_hash=passwords.hash_password(form.password),
            created_at=clock.now(),
            email_verified_at=clock.now() if verified else None,
        )
        .on_conflict_do_nothing(constraint="uq_account_email")
        .returning(Account)
    )
    return db.scalars(statement).one_or_none()


def grant_role(db: Session, account_id: int, role: Role) -> None:
    """Give the account `role`; granting a role it already has changes nothing."""
    statement = (
        insert(AccountRole)
        .values(account_id=account_id, role=role.value, granted_at=clock.now())
        .on_conflict_do_nothing(index_elements=["account_id", "role"])
    )
    db.execute(statement)


def sign_up(
    db: Session,
    form: SignUpForm,
    request: Request,
    response: Response,
    settings: Settings,
    on_created: Callable[[Account], None],
) -> Viewer:
    """Create the account and sign the browser in; 409 `account_exists` for a taken email.
    `on_created` runs for the new account (the router queues its confirmation mail).

    The form is already validated and normalised (trimmed name, trimmed lower-case email).
    """
    account = create_account(db, form, verified=False)
    if account is None:
        logger.info("auth.sign_up outcome=exists")
        raise ApiError(409, "account_exists", "An account with this email already exists.")
    sessions.start(db, account.id, request, response, settings)
    on_created(account)
    logger.info("auth.sign_up outcome=created account_id=%s", account.id)
    return _viewer(db, account)


def viewer_for(request: Request, db: Session) -> Viewer | None:
    """The shell's viewer for the request's session cookie; None for a visitor."""
    account = sessions.account_for(db, request)
    return _viewer(db, account) if account is not None else None


def limit_sign_in_by_address(request: Request, settings: Settings) -> None:
    """`AUTH_ATTEMPTS_PER_MINUTE` sign-ins per client address, counted before validation
    (roadmap Decisions "login throttling")."""
    _throttle(request, "sign-in", client_address(request), settings.auth_attempts_per_minute)


def _throttle(request: Request, bucket: str, value: str, per_minute: int) -> None:
    """`enforce_limit`, logging `auth.sign_in outcome=throttled` when it refuses."""
    try:
        enforce_limit(request, bucket, value, per_minute)
    except ApiError:
        logger.info("auth.sign_in outcome=throttled")
        raise


def account_with_email(db: Session, email: str) -> Account | None:
    """The account with `email` and its roles, in one query."""
    statement = (
        select(Account).options(joinedload(Account.role_grants)).where(Account.email == email)
    )
    return db.scalars(statement).unique().one_or_none()


def _refuse_credentials() -> NoReturn:
    """roadmap Decisions "generic auth errors": one answer whether the email or the password
    was wrong, so nobody learns which emails have an account."""
    logger.info("auth.sign_in outcome=failed")
    raise ApiError(401, "invalid_credentials", "Email or password is incorrect.")


def sign_in(
    db: Session, form: SignInForm, request: Request, response: Response, settings: Settings
) -> Viewer:
    """Sign the browser in; 401 `invalid_credentials` for an unknown email or a wrong password
    alike, 429 after `SIGN_IN_PER_EMAIL_PER_MINUTE` attempts for one email from any address.

    The per-email count comes before the password check and counts successes too, so the limit
    cannot be probed. On success the account's expired sessions go, an outdated hash is
    replaced, and the browser gets a new session (the one its cookie named ends).
    """
    _throttle(request, "sign-in-email", form.email, settings.sign_in_per_email_per_minute)
    account = account_with_email(db, form.email)
    if account is None:
        # One argon2 verify all the same, so the time taken does not reveal an unknown email.
        passwords.verify_password(passwords.dummy_hash(), form.password)
        _refuse_credentials()
    if not passwords.verify_password(account.password_hash, form.password):
        _refuse_credentials()
    if passwords.needs_rehash(account.password_hash):
        account.password_hash = passwords.hash_password(form.password)
    sessions.end_expired(db, account.id)
    sessions.start(db, account.id, request, response, settings)
    logger.info("auth.sign_in outcome=succeeded account_id=%s", account.id)
    return _viewer(db, account)


def sign_out(db: Session, request: Request, response: Response) -> None:
    """End the browser's session, if it has one, and clear the cookie; always succeeds."""
    sessions.end(db, request, response)
    logger.info("auth.sign_out")
