"""Which path "My roadmap" opens for an account (spec feature `my-map`)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.onboarding.models import PathTarget
from app.roadmaps.models import Path


def current_path_slug(session: Session, account_id: int) -> str | None:
    """The live path of the account's latest saved target, else the first live path.

    Targets on paths that are no longer live are skipped. The first live path is
    ordered by `(display_order, slug)`, as the roadmaps list. None when no path is live.
    """
    targeted = session.scalar(
        select(Path.slug)
        .join(PathTarget, PathTarget.path_id == Path.id)
        .where(PathTarget.account_id == account_id, Path.status == "live")
        .order_by(PathTarget.updated_at.desc(), Path.slug)
        .limit(1)
    )
    if targeted is not None:
        return targeted
    return session.scalar(
        select(Path.slug)
        .where(Path.status == "live")
        .order_by(Path.display_order, Path.slug)
        .limit(1)
    )
