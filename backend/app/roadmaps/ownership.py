"""Who owns a path: the account behind the path's owner profile (ADR 0005, 0007).

A path's `owner_id` names a trainer profile; `trainers.user_id` links that profile to the
account that runs it. Shared by the path editor, the owner overview and the admin screens.
"""

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.roadmaps.models import Path
from app.trainers.models import Trainer


def owner_account_id(session: Session, path_id: int) -> int | None:
    """The account that owns the path, or None when it has no owner or the owner has no account."""
    return session.scalar(
        select(Trainer.user_id).join(Path, Path.owner_id == Trainer.id).where(Path.id == path_id)
    )


def owns_any_path(session: Session, account_id: int) -> bool:
    """True when at least one path (any status) belongs to the account."""
    return bool(
        session.scalar(
            select(exists().where(Path.owner_id == Trainer.id, Trainer.user_id == account_id))
        )
    )


def owned_paths(
    session: Session, account_id: int, *, limit: int | None = None, offset: int = 0
) -> list[Path]:
    """The account's paths in catalogue order (`display_order`, `slug`), any status."""
    statement = (
        select(Path)
        .join(Trainer, Path.owner_id == Trainer.id)
        .where(Trainer.user_id == account_id)
        .order_by(Path.display_order, Path.slug)
        .offset(offset)
    )
    if limit is not None:
        statement = statement.limit(limit)
    return list(session.scalars(statement))


def count_owned_paths(session: Session, account_id: int) -> int:
    """How many paths the account owns."""
    return (
        session.scalar(
            select(func.count())
            .select_from(Path)
            .join(Trainer, Path.owner_id == Trainer.id)
            .where(Trainer.user_id == account_id)
        )
        or 0
    )
