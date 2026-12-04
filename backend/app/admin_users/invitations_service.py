"""Inviting a trainer by email and accepting the invitation (spec feature 3, ADR 0007).

Only the SHA-256 of the 32-byte token is stored. One pending invitation per email: inviting
again replaces it. Accepting runs under a row lock, so one token grants once however many
requests race.
"""

import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.admin_users import invitation_mail
from app.admin_users.models import TrainerInvitation
from app.admin_users.schemas import Accepted, InvitationSent, InviteForm, ProfileOption
from app.auth import service as auth_service
from app.auth.models import Account, AccountRole
from app.auth.policies import CurrentAccount
from app.auth.schemas import Role
from app.contact.mailer import Mailer, MailUnavailableError
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.pagination import Page, PageParams
from app.core.settings import Settings
from app.trainers.models import Trainer

logger = logging.getLogger("tadrij.admin")

INVITATION_LIFETIME = timedelta(days=14)  # design/roadmap: an invitation lasts 14 days
TOKEN_BYTES = 32


def hash_token(token: str) -> str:
    """The stored form of a token: lower-case hex SHA-256."""
    return hashlib.sha256(token.encode()).hexdigest()


def _option(trainer: Trainer) -> ProfileOption:
    return ProfileOption(slug=trainer.slug, name=Localized(ar=trainer.name_ar, en=trainer.name_en))


def _refuse_existing_trainer(db: Session, email: str) -> None:
    """409 `already_trainer` when an account with this email holds the trainer role."""
    holds_role = (
        select(AccountRole.account_id)
        .join(Account, Account.id == AccountRole.account_id)
        .where(Account.email == email, AccountRole.role == Role.trainer.value)
    )
    if db.scalar(select(holds_role.exists())):
        raise ApiError(409, "already_trainer", "This person is already a trainer.")


def _unlinked_profile(db: Session, slug: str) -> Trainer:
    """The trainer profile `slug`; 404 `trainer_not_found`, 409 `trainer_profile_taken`."""
    trainer = db.scalar(select(Trainer).where(Trainer.slug == slug))
    if trainer is None:
        raise ApiError(404, "trainer_not_found", "No such trainer profile.")
    if trainer.user_id is not None:
        raise ApiError(409, "trainer_profile_taken", "This profile already belongs to an account.")
    return trainer


def _replace_pending(db: Session, email: str) -> None:
    """Drop the email's pending invitation, serialising racing invites for that email."""
    db.execute(select(func.pg_advisory_xact_lock(func.hashtext(f"trainer-invitation:{email}"))))
    db.execute(
        delete(TrainerInvitation).where(
            TrainerInvitation.email == email, TrainerInvitation.accepted_at.is_(None)
        )
    )


def invite(
    db: Session, actor: CurrentAccount, form: InviteForm, mailer: Mailer, settings: Settings
) -> InvitationSent:
    """Store a fresh invitation for the email and mail the link; the caller commits.

    The mail is sent before the commit and a delivery failure raises 503, which rolls the
    invitation back, so no row exists for a link nobody received.
    """
    _refuse_existing_trainer(db, form.email)
    trainer = _unlinked_profile(db, form.trainer_slug) if form.trainer_slug else None
    token = secrets.token_urlsafe(TOKEN_BYTES)
    now = clock.now()
    _replace_pending(db, form.email)
    invitation = TrainerInvitation(
        email=form.email,
        token_hash=hash_token(token),
        trainer_id=trainer.id if trainer else None,
        invited_by=actor.id,
        created_at=now,
        expires_at=now + INVITATION_LIFETIME,
    )
    db.add(invitation)
    db.flush()
    message = invitation_mail.compose(settings, form.email, token, invitation.expires_at)
    try:
        mailer.send(message)
    except MailUnavailableError:
        raise ApiError(
            503, "mail_unavailable", "We could not send the invitation. Try again later."
        ) from None
    logger.info("admin.invitation_sent invitation_id=%s actor=%s", invitation.id, actor.id)
    return InvitationSent(
        email=invitation.email,
        expires_at=invitation.expires_at,
        trainer=_option(trainer) if trainer else None,
    )


def unlinked_profiles(db: Session, page: PageParams) -> Page[ProfileOption]:
    """Trainer profiles no account runs yet, in display order, for the invite form's select."""
    unlinked = Trainer.user_id.is_(None)
    total = db.scalar(select(func.count()).select_from(Trainer).where(unlinked)) or 0
    rows = db.scalars(
        select(Trainer)
        .where(unlinked)
        .order_by(Trainer.display_order, Trainer.slug)
        .limit(page.limit)
        .offset(page.offset)
    )
    return Page[ProfileOption](
        items=[_option(row) for row in rows], total=total, limit=page.limit, offset=page.offset
    )


def _not_found() -> ApiError:
    """The one answer for an unknown and an already used token (no oracle)."""
    return ApiError(404, "invitation_not_found", "This invitation does not exist.")


def _lock_pending(db: Session, token: str) -> TrainerInvitation:
    """The invitation of `token`, row-locked; 404 when unknown or already accepted."""
    digest = hash_token(token)
    invitation = db.scalars(
        select(TrainerInvitation)
        .where(TrainerInvitation.token_hash == digest)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one_or_none()
    if invitation is None or invitation.accepted_at is not None:
        raise _not_found()
    return invitation


def _link_profile(db: Session, trainer_id: int | None, account_id: int) -> bool:
    """Point the profile at the account if both are still unlinked; whether it was linked."""
    if trainer_id is None:
        return False
    other = aliased(Trainer)
    account_has_profile = select(other.id).where(other.user_id == account_id).exists()
    statement = (
        update(Trainer)
        .where(Trainer.id == trainer_id, Trainer.user_id.is_(None), ~account_has_profile)
        .values(user_id=account_id)
        .returning(Trainer.id)
    )
    try:
        with db.begin_nested():
            return db.scalar(statement) is not None
    except IntegrityError:  # the account got a profile in a racing request
        return False


def accept(db: Session, account: CurrentAccount, token: str) -> Accepted:
    """Make the signed-in account a trainer; the caller commits.

    Order of refusals: unknown or used 404, expired 410 (at `expires_at` exactly), another
    account's invitation 403. The account's email is read here and never returned.
    """
    invitation = _lock_pending(db, token)
    if clock.now() >= invitation.expires_at:
        raise ApiError(410, "invitation_expired", "This invitation has expired.")
    email = db.scalar(select(Account.email).where(Account.id == account.id))
    if email is None or not hmac.compare_digest(email.encode(), invitation.email.encode()):
        raise ApiError(
            403,
            "invitation_wrong_account",
            "This invitation was sent to a different email address.",
        )
    auth_service.grant_role(db, account.id, Role.trainer)
    linked = _link_profile(db, invitation.trainer_id, account.id)
    invitation.accepted_at = clock.now()
    db.flush()
    logger.info(
        "admin.invitation_accepted invitation_id=%s account_id=%s linked=%s",
        invitation.id,
        account.id,
        linked,
    )
    return Accepted(profile_linked=linked)
