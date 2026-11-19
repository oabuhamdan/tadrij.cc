"""Account rules: creating an account, and who the shell's viewer is (spec feature 1)."""

import logging

from fastapi import Request, Response
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth import passwords, sessions
from app.auth.models import Account
from app.auth.schemas import SignUpForm
from app.core import clock
from app.core.errors import ApiError
from app.core.settings import Settings
from app.site.schemas import Panel, Viewer

logger = logging.getLogger("masar.auth")


def panels_for(account: Account) -> list[Panel]:
    """The panels the account may open (design note `s_panels`): every account is a student."""
    return [Panel.student]


def _viewer(account: Account) -> Viewer:
    return Viewer(display_name=account.display_name, panels=panels_for(account))


def _insert_account(db: Session, form: SignUpForm) -> Account | None:
    """Insert the account and return it; None when the email is taken.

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
        )
        .on_conflict_do_nothing(constraint="uq_account_email")
        .returning(Account)
    )
    return db.scalars(statement).one_or_none()


def sign_up(
    db: Session, form: SignUpForm, request: Request, response: Response, settings: Settings
) -> Viewer:
    """Create the account and sign the browser in; 409 `account_exists` for a taken email.

    The form is already validated and normalised (trimmed name, trimmed lower-case email).
    """
    account = _insert_account(db, form)
    if account is None:
        logger.info("auth.sign_up outcome=exists")
        raise ApiError(409, "account_exists", "An account with this email already exists.")
    sessions.start(db, account.id, request, response, settings)
    logger.info("auth.sign_up outcome=created account_id=%s", account.id)
    return _viewer(account)


def viewer_for(request: Request, db: Session) -> Viewer | None:
    """The shell's viewer for the request's session cookie; None for a visitor."""
    account = sessions.account_for(db, request)
    return _viewer(account) if account is not None else None
