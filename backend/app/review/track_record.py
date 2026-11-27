"""An author's history across all paths and the trust label the owner sees (design O06)."""

from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.contributions.models import Contribution
from app.review import rules

Trust = Literal["new", "trusted"]


@dataclass(frozen=True)
class TrackRecord:
    """How many of an author's decided contributions were accepted."""

    accepted: int
    decided: int

    @property
    def trust(self) -> Trust:
        """`trusted` from 2 accepted and at least 75% accepted of decided, else `new`."""
        if self.accepted < rules.TRUSTED_MIN_ACCEPTED:
            return "new"
        return "trusted" if self.accepted >= rules.TRUSTED_MIN_RATIO * self.decided else "new"


def track_records(session: Session, account_ids: Collection[int]) -> dict[int, TrackRecord]:
    """The record of each author in one query; hidden and undecided rows count in nothing."""
    if not account_ids:
        return {}
    accepted = func.count(case((Contribution.status == "accepted", 1)))
    rows = session.execute(
        select(Contribution.account_id, accepted, func.count())
        .where(
            Contribution.account_id.in_(account_ids),
            Contribution.status.in_(rules.DECISION_STATUSES),
            Contribution.hidden_at.is_(None),
        )
        .group_by(Contribution.account_id)
    ).all()
    found = {account_id: TrackRecord(accepted, decided) for account_id, accepted, decided in rows}
    return {account_id: found.get(account_id, TrackRecord(0, 0)) for account_id in account_ids}
