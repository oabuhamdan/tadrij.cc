"""Granting and revoking `trainer` and `admin` with guards (spec feature 2 `role-management`)."""

import logging

from sqlalchemy import delete, exists, select
from sqlalchemy.orm import Session

from app.admin_users import users_service
from app.admin_users.schemas import AdminUser, RolesForm
from app.auth import service as auth_service
from app.auth.models import Account, AccountRole
from app.auth.schemas import Role
from app.core.errors import ApiError
from app.roadmaps.models import Path
from app.trainers.models import Trainer

logger = logging.getLogger("tadrij.admin")


def _lock_admins(db: Session) -> set[int]:
    """Lock every `admin` grant in id order and return the holders' account ids.

    Revocations of admin queue here one at a time; the fixed order cannot deadlock, and a
    waiter sees the committed result of the one before it, so two admins removing each other
    cannot leave none.
    """
    statement = (
        select(AccountRole.account_id)
        .where(AccountRole.role == Role.admin.value)
        .order_by(AccountRole.account_id)
        .with_for_update()
    )
    return set(db.scalars(statement))


def _lock_account(db: Session, account_id: int) -> Account:
    """The target account with its row locked; 404 `user_not_found` when it does not exist."""
    account = db.scalars(
        select(Account)
        .where(Account.id == account_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one_or_none()
    if account is None:
        raise ApiError(404, "user_not_found", "No such user.")
    return account


def _owns_paths(db: Session, account_id: int) -> bool:
    """Whether the account's linked trainer profile owns a path of any status."""
    statement = select(exists().where(Trainer.user_id == account_id, Path.owner_id == Trainer.id))
    return bool(db.scalar(statement))


def _guard_admin_revocation(db: Session, actor_id: int, target_id: int) -> None:
    """Refuse removing your own admin role or the last one (spec: Rules)."""
    if actor_id == target_id:
        raise ApiError(409, "cannot_remove_own_admin", "You cannot remove your own admin role.")
    admins = _lock_admins(db)
    if not admins - {target_id}:
        raise ApiError(409, "last_admin", "There must be at least one admin.")
    if actor_id not in admins:
        # A concurrent change removed the actor's admin role after the request was authorized.
        raise ApiError(403, "forbidden", "You do not have access to this.")


def _revoke(db: Session, account_id: int, role: Role) -> None:
    db.execute(
        delete(AccountRole).where(
            AccountRole.account_id == account_id, AccountRole.role == role.value
        )
    )


def set_roles(db: Session, actor_id: int, account_id: int, wanted: RolesForm) -> AdminUser:
    """Make the account's stored roles exactly `wanted` and return it; the caller commits.

    Takes row locks (admin grants when admin goes away, then the target account) so the
    guards hold when requests race. Idempotent: the same body twice changes nothing.
    """
    revoking_admin = not wanted.admin and _has_role(db, account_id, Role.admin)
    if revoking_admin:
        _guard_admin_revocation(db, actor_id, account_id)
    account = _lock_account(db, account_id)
    before = account.roles
    after = {Role.trainer: wanted.trainer, Role.admin: wanted.admin}
    if Role.trainer in before and not wanted.trainer and _owns_paths(db, account_id):
        raise ApiError(
            409,
            "owns_paths",
            "Reassign this person's paths before removing the trainer role.",
        )
    granted = sorted(role.value for role, on in after.items() if on and role not in before)
    revoked = sorted(role.value for role, on in after.items() if not on and role in before)
    for role_name in granted:
        auth_service.grant_role(db, account_id, Role(role_name))
    for role_name in revoked:
        _revoke(db, account_id, Role(role_name))
    if granted or revoked:
        logger.info(
            "admin.roles_changed actor=%s target=%s granted=%s revoked=%s",
            actor_id,
            account_id,
            ",".join(granted),
            ",".join(revoked),
        )
    db.expire_all()
    user = users_service.get_user(db, actor_id, account_id)
    if user is None:  # locked above, so it cannot vanish; keeps the type honest
        raise ApiError(404, "user_not_found", "No such user.")
    return user


def _has_role(db: Session, account_id: int, role: Role) -> bool:
    """Whether the account holds the stored `role` right now."""
    return bool(
        db.scalar(
            select(
                exists().where(AccountRole.account_id == account_id, AccountRole.role == role.value)
            )
        )
    )
