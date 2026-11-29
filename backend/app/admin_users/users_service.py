"""The users directory: accounts with their roles and owned paths (spec feature 1)."""

from collections import defaultdict
from collections.abc import Sequence
from typing import NamedTuple

from sqlalchemy import ColumnElement, Select, and_, exists, func, not_, or_, select
from sqlalchemy.orm import Session

from app.admin_users.schemas import (
    AdminUser,
    AdminUserOwnedPath,
    RoleCounts,
    RoleFilter,
    UserPage,
    UserRole,
)
from app.auth.models import Account, AccountRole
from app.core.i18n import Localized
from app.core.pagination import PageParams
from app.roadmaps.models import Path
from app.trainers.models import Trainer


class UserQuery(NamedTuple):
    """What the directory was asked for: search text (already stripped), role pill, window."""

    q: str | None
    role: RoleFilter
    page: PageParams


def _has_stored_role(role: str) -> ColumnElement[bool]:
    return exists().where(AccountRole.account_id == Account.id, AccountRole.role == role)


def _is_admin() -> ColumnElement[bool]:
    return _has_stored_role("admin")


def _is_trainer() -> ColumnElement[bool]:
    return _has_stored_role("trainer")


def _is_owner() -> ColumnElement[bool]:
    """Owner is derived: the account runs a trainer profile that owns a path (ADR 0006)."""
    return exists().where(Trainer.user_id == Account.id, Path.owner_id == Trainer.id)


def _is_student() -> ColumnElement[bool]:
    """A plain learner: none of the other roles (spec "Roles in the table")."""
    return and_(not_(_is_admin()), not_(_is_trainer()), not_(_is_owner()))


def _role_condition(role: RoleFilter) -> ColumnElement[bool] | None:
    match role:
        case RoleFilter.admin:
            return _is_admin()
        case RoleFilter.trainer:
            return _is_trainer()
        case RoleFilter.owner:
            return _is_owner()
        case RoleFilter.student:
            return _is_student()
        case RoleFilter.all:
            return None


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _search_condition(q: str) -> ColumnElement[bool]:
    """Case-insensitive substring of name or email; `%`, `_` and `\\` match themselves."""
    pattern = f"%{_escape_like(q)}%"
    return or_(
        Account.display_name.ilike(pattern, escape="\\"), Account.email.ilike(pattern, escape="\\")
    )


def _with_roles() -> Select[Account, bool, bool, bool]:
    return select(Account, _is_admin(), _is_trainer(), _is_owner())


def _roles(is_admin: bool, is_trainer: bool, is_owner: bool) -> list[UserRole]:
    """The roles to show, ordered admin, trainer, owner, student; never empty."""
    roles: list[UserRole] = []
    if is_admin:
        roles.append("admin")
    if is_trainer:
        roles.append("trainer")
    if is_owner:
        roles.append("owner")
    return roles or ["student"]


def _owned_paths(db: Session, account_ids: list[int]) -> dict[int, list[AdminUserOwnedPath]]:
    """The paths each account owns, by `display_order, slug`, in one query."""
    statement = (
        select(Trainer.user_id, Path.slug, Path.title_ar, Path.title_en)
        .join(Path, Path.owner_id == Trainer.id)
        .where(Trainer.user_id.in_(account_ids))
        .order_by(Path.display_order, Path.slug)
    )
    owned: dict[int, list[AdminUserOwnedPath]] = defaultdict(list)
    for user_id, slug, title_ar, title_en in db.execute(statement):
        if user_id is None:
            continue
        owned[user_id].append(
            AdminUserOwnedPath(slug=slug, title=Localized(ar=title_ar, en=title_en))
        )
    return owned


def _present(
    db: Session, viewer_id: int, rows: Sequence[tuple[Account, bool, bool, bool]]
) -> list[AdminUser]:
    owned = _owned_paths(db, [row[0].id for row in rows]) if rows else {}
    return [
        AdminUser(
            id=account.id,
            display_name=account.display_name,
            email=account.email,
            roles=_roles(is_admin, is_trainer, is_owner),
            paths=owned.get(account.id, []),
            created_at=account.created_at,
            is_self=account.id == viewer_id,
        )
        for account, is_admin, is_trainer, is_owner in rows
    ]


def role_counts(db: Session) -> RoleCounts:
    """Accounts per pill over all accounts, in one query."""
    statement = select(
        func.count(),
        func.count().filter(_is_student()),
        func.count().filter(_is_trainer()),
        func.count().filter(_is_owner()),
        func.count().filter(_is_admin()),
    ).select_from(Account)
    total, student, trainer, owner, admin = db.execute(statement).one()
    return RoleCounts(all=total, student=student, trainer=trainer, owner=owner, admin=admin)


def list_users(db: Session, viewer_id: int, query: UserQuery) -> UserPage:
    """One page of accounts, newest first, narrowed by search text and role pill."""
    conditions: list[ColumnElement[bool]] = []
    role_condition = _role_condition(query.role)
    if role_condition is not None:
        conditions.append(role_condition)
    if query.q:
        conditions.append(_search_condition(query.q))
    total = db.scalar(select(func.count()).select_from(Account).where(*conditions)) or 0
    statement = (
        _with_roles()
        .where(*conditions)
        .order_by(Account.created_at.desc(), Account.id.desc())
        .limit(query.page.limit)
        .offset(query.page.offset)
    )
    rows = list(db.execute(statement))
    return UserPage(
        items=_present(db, viewer_id, rows),
        total=total,
        limit=query.page.limit,
        offset=query.page.offset,
        counts=role_counts(db),
    )


def get_user(db: Session, viewer_id: int, account_id: int) -> AdminUser | None:
    """One account as the directory shows it, or None when there is no such account."""
    row = db.execute(_with_roles().where(Account.id == account_id)).one_or_none()
    return _present(db, viewer_id, [row])[0] if row else None
