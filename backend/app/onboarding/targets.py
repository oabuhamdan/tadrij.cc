"""Target depth per account and path: the module items 6 and 7 import (no HTTP here).

The account id always comes from the session, never from a URL or body.
"""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core import clock
from app.onboarding.models import PathTarget
from app.onboarding.schemas import Depth


def get_target(session: Session, account_id: int, path_id: int) -> Depth | None:
    """The account's saved target depth for the path, or None when it never chose one."""
    number = session.scalars(
        select(PathTarget.depth).where(
            PathTarget.account_id == account_id, PathTarget.path_id == path_id
        )
    ).one_or_none()
    return None if number is None else Depth.from_number(number)


def save_target(session: Session, account_id: int, path_id: int, depth: Depth) -> None:
    """Upsert the target; two racing saves leave the last one (`ON CONFLICT DO UPDATE`)."""
    values = {
        "account_id": account_id,
        "path_id": path_id,
        "depth": depth.number,
        "updated_at": clock.now(),
    }
    session.execute(
        insert(PathTarget)
        .values(**values)
        .on_conflict_do_update(
            index_elements=["account_id", "path_id"],
            set_={"depth": depth.number, "updated_at": values["updated_at"]},
        )
    )
