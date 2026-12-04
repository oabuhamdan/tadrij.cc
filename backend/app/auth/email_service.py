"""Email confirmation and password reset rules (ADR 0016).

Tokens are signed and expiring (`email_tokens`); a bad, tampered, expired or already used one
is always the same 400 `invalid_token`, so nothing says why or whether an email has an account.
"""

import logging
from email.message import EmailMessage
from typing import NoReturn

from fastapi import BackgroundTasks, Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth import account_mail, email_tokens, passwords
from app.auth.email_tokens import Purpose
from app.auth.models import Account, AccountSession
from app.auth.schemas import ForgotPasswordForm, ResetPasswordForm
from app.contact.mailer import Mailer
from app.core import clock
from app.core.errors import ApiError
from app.core.rate_limit import enforce_limit
from app.core.settings import Settings

logger = logging.getLogger("tadrij.auth")

RESEND_PER_MINUTE = 1  # per account
FORGOT_PER_EMAIL_PER_MINUTE = 3
# A reset token for an address without an account is made the same way, from this hash.
_NO_ACCOUNT_FINGERPRINT = email_tokens.password_fingerprint("no-account")


def _invalid_token() -> NoReturn:
    raise ApiError(400, "invalid_token", "This link is invalid or has expired.")


def _verification_message(settings: Settings, account: Account) -> EmailMessage:
    token = email_tokens.issue(settings.secret_key, Purpose.verify_email, {"a": account.id})
    return account_mail.compose_verification(settings, account.email, token)


def queue_verification(
    settings: Settings, mailer: Mailer, background: BackgroundTasks, account: Account
) -> None:
    """Mail the confirmation link after the response; a mail outage only logs a warning, so
    sign-up answers as it always did."""
    message = _verification_message(settings, account)
    background.add_task(account_mail.deliver, mailer, message)


def _account_id_in(payload: dict[str, object] | None, key: str) -> int | None:
    value = None if payload is None else payload.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def verify_email(db: Session, settings: Settings, token: str) -> None:
    """Mark the token's account verified (again is fine); 400 `invalid_token` otherwise."""
    payload = email_tokens.read(settings.secret_key, Purpose.verify_email, token)
    account_id = _account_id_in(payload, "a")
    account = db.get(Account, account_id) if account_id is not None else None
    if account is None:
        _invalid_token()
    if account.email_verified_at is None:
        account.email_verified_at = clock.now()
        logger.info("auth.email_verified account_id=%s", account.id)


def resend_verification(
    db: Session, request: Request, settings: Settings, mailer: Mailer, account_id: int
) -> None:
    """Mail the signed-in account a new link, once a minute; nothing when already verified;
    503 `mail_unavailable` when the mail cannot go out."""
    enforce_limit(request, "resend-verification", str(account_id), RESEND_PER_MINUTE)
    account = db.get(Account, account_id)
    if account is None or account.email_verified_at is not None:
        return
    if not account_mail.deliver(mailer, _verification_message(settings, account)):
        raise ApiError(
            503, "mail_unavailable", "We could not send the email right now. Try again later."
        )


def forgot_password(
    db: Session,
    request: Request,
    settings: Settings,
    mailer: Mailer,
    background: BackgroundTasks,
    form: ForgotPasswordForm,
) -> None:
    """Mail a reset link when the address has an account; the caller answers the same either way.

    Both cases look up the account, sign a token and compose a mail; only the send, which runs
    after the response, differs. The per-email count includes unknown addresses.
    """
    enforce_limit(request, "forgot-password-email", form.email, FORGOT_PER_EMAIL_PER_MINUTE)
    account = db.scalars(select(Account).where(Account.email == form.email)).one_or_none()
    fingerprint = (
        email_tokens.password_fingerprint(account.password_hash)
        if account is not None
        else _NO_ACCOUNT_FINGERPRINT
    )
    account_id = account.id if account is not None else 0
    token = email_tokens.issue(
        settings.secret_key, Purpose.reset_password, {"a": account_id, "h": fingerprint}
    )
    message = account_mail.compose_reset(settings, form.email, token)
    if account is not None:
        background.add_task(account_mail.deliver, mailer, message)
        logger.info("auth.password_reset outcome=requested account_id=%s", account.id)


def reset_password(db: Session, settings: Settings, form: ResetPasswordForm) -> None:
    """Set the new password for a valid, unused reset token; 400 `invalid_token` otherwise.

    The token is bound to the password hash it was issued against, so it dies once used. All
    the account's sessions end, and the address counts as verified (the inbox proved it).
    """
    payload = email_tokens.read(settings.secret_key, Purpose.reset_password, form.token)
    account_id = _account_id_in(payload, "a")
    account = (
        db.scalars(select(Account).where(Account.id == account_id).with_for_update()).one_or_none()
        if account_id is not None
        else None
    )
    expected = None if payload is None else payload.get("h")
    if account is None or expected != email_tokens.password_fingerprint(account.password_hash):
        _invalid_token()
    account.password_hash = passwords.hash_password(form.password)
    if account.email_verified_at is None:
        account.email_verified_at = clock.now()
    db.execute(delete(AccountSession).where(AccountSession.account_id == account.id))
    logger.info("auth.password_reset outcome=done account_id=%s", account.id)
