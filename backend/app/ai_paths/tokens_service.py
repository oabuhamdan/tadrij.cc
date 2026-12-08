"""Issuing, listing and revoking AI path tokens (ADR 0017).

The secret is `tdj_` plus 32 random url-safe bytes. Only its SHA-256 is stored: the secret has
256 bits of entropy, so a fast hash cannot be brute-forced and the lookup by hash is one query.
"""

import hashlib
import logging
import secrets
from collections.abc import Sequence
from datetime import timedelta
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai_paths import settings_service
from app.ai_paths.models import AiToken, Scope
from app.ai_paths.schemas import IssuedToken, TokenRow
from app.ai_paths.scope_rules import issue_problem, scopes_of
from app.auth.models import Account
from app.core import clock
from app.core.errors import ApiError
from app.core.pagination import Page, PageParams
from app.fields.models import Field
from app.trainers.models import Trainer

logger = logging.getLogger("tadrij.admin")

SECRET_PREFIX = "tdj_"  # noqa: S105 - a public marker, not a secret
PREFIX_LENGTH = 8
MAX_ACTIVE_TOKENS = 20
ISSUE_LOCK = "ai-token-issue"
SCOPE_ORDER: tuple[Scope, ...] = ("paths:create", "paths:edit", "paths:publish", "paths:all")


def hash_secret(secret: str) -> str:
    """The SHA-256 hex stored and looked up in place of the secret."""
    return hashlib.sha256(secret.encode()).hexdigest()


def _status(token: AiToken) -> Literal["active", "expired", "revoked"]:
    """`revoked` beats `expired` beats `active`, on the app clock."""
    if token.revoked_at is not None:
        return "revoked"
    return "expired" if token.expires_at <= clock.now() else "active"


def _row(token: AiToken, issued_by: str) -> TokenRow:
    return TokenRow(
        id=token.id,
        label=token.label,
        prefix=token.token_prefix,
        scopes=sorted(scopes_of(token.scopes), key=SCOPE_ORDER.index),
        status=_status(token),
        created_at=token.created_at,
        expires_at=token.expires_at,
        last_used_at=token.last_used_at,
        revoked_at=token.revoked_at,
        issued_by=issued_by,
    )


def _ensure_trainer_profile(session: Session, admin_id: int, display_name: str) -> None:
    """Give the admin a minimal trainer profile when they have none: an AI-created path is
    owned by the issuing admin's profile (ADR 0005, 0017). Named after the account, no
    role granted, no paths until the admin gets one."""
    if session.scalar(select(Trainer.id).where(Trainer.user_id == admin_id)) is not None:
        return
    field_id = session.scalar(select(Field.id).order_by(Field.display_order, Field.slug).limit(1))
    if field_id is None:
        raise ApiError(409, "no_field", "Create a field before issuing a token.")
    slug = f"admin-{admin_id}"
    if session.scalar(select(Trainer.id).where(Trainer.slug == slug)) is not None:
        slug = f"{slug}-{secrets.token_hex(3)}"
    session.add(
        Trainer(
            slug=slug,
            name_ar=display_name,
            name_en=display_name,
            role_ar="مشرف",
            role_en="Admin",
            field_id=field_id,
            user_id=admin_id,
            display_order=99,
            listed=False,
            created_at=clock.now(),
        )
    )
    session.flush()


def _active_count(session: Session, admin_id: int) -> int:
    return (
        session.scalar(
            select(func.count())
            .select_from(AiToken)
            .where(
                AiToken.admin_account_id == admin_id,
                AiToken.revoked_at.is_(None),
                AiToken.expires_at > clock.now(),
            )
        )
        or 0
    )


def issue(
    session: Session, admin_id: int, label: str, days: int, scopes: Sequence[Scope]
) -> IssuedToken:
    """Create a token for `admin_id`; the secret is returned here and never again.

    409 `ai_paths_disabled` while the switch is off, 409 `too_many_tokens` at 20 active ones,
    422 `validation_error` (`fields.scopes`) for scopes that are empty, unknown, repeated or
    `paths:all` without edit or publish. A token never gains scopes afterwards.
    """
    problem = issue_problem(scopes)
    if problem is not None:
        raise ApiError(422, "validation_error", "Some fields are invalid.", {"scopes": problem})
    if not settings_service.is_enabled(session):
        raise ApiError(409, "ai_paths_disabled", "Turn on AI path creation first.")
    session.execute(select(func.pg_advisory_xact_lock(func.hashtext(f"{ISSUE_LOCK}:{admin_id}"))))
    admin = session.get(Account, admin_id)
    if admin is None:
        raise ApiError(401, "not_signed_in", "Sign in to continue.")
    if _active_count(session, admin_id) >= MAX_ACTIVE_TOKENS:
        raise ApiError(409, "too_many_tokens", "Revoke a token before issuing another.")
    _ensure_trainer_profile(session, admin_id, admin.display_name)
    secret = SECRET_PREFIX + secrets.token_urlsafe(32)
    now = clock.now()
    token = AiToken(
        admin_account_id=admin_id,
        label=label,
        token_hash=hash_secret(secret),
        token_prefix=secret[:PREFIX_LENGTH],
        scopes=list(scopes),
        created_at=now,
        expires_at=now + timedelta(days=days),
    )
    session.add(token)
    session.flush()
    logger.info("admin.ai_token_issued token=%s actor=%s", token.id, admin_id)
    return IssuedToken(token=_row(token, admin.display_name), secret=secret)


def list_tokens(session: Session, page: PageParams) -> Page[TokenRow]:
    """One page of every admin's tokens, newest first: two statements whatever the size."""
    rows = session.execute(
        select(AiToken, Account.display_name)
        .join(Account, Account.id == AiToken.admin_account_id)
        .order_by(AiToken.created_at.desc(), AiToken.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(AiToken)) or 0
    return Page[TokenRow](
        items=[_row(token, name) for token, name in rows],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


def revoke(session: Session, token_id: int, actor_id: int) -> None:
    """Revoke a token at once; revoking a revoked one changes nothing. 404 `token_not_found`."""
    token = session.scalar(select(AiToken).where(AiToken.id == token_id).with_for_update())
    if token is None:
        raise ApiError(404, "token_not_found", "No such token.")
    if token.revoked_at is not None:
        return
    token.revoked_at = clock.now()
    token.revoked_by_account_id = actor_id
    session.flush()
    logger.info("admin.ai_token_revoked token=%s actor=%s", token_id, actor_id)
