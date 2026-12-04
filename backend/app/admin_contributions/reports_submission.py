"""A learner reports an accepted contribution (spec feature 1 `reports`)."""

import logging

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.admin_contributions.models import ContributionReport
from app.contributions.models import Contribution
from app.core import clock
from app.core.errors import ApiError
from app.roadmaps.models import Path, Topic

logger = logging.getLogger("tadrij.report")


def report_contribution(
    session: Session, contribution_id: int, reporter_id: int, reason: str
) -> None:
    """Store one open report by `reporter_id`; 409 when they already reported it.

    Only an accepted, not hidden contribution of a live path that someone else wrote can be
    reported; any other is the same 404, so a draft or a hidden row is not revealed. The row is
    locked so a racing hide cannot slip between the check and the insert.
    """
    author_id = session.scalar(
        select(Contribution.account_id)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(
            Path.status == "live",
            Contribution.id == contribution_id,
            Contribution.status == "accepted",
            Contribution.hidden_at.is_(None),
        )
        .with_for_update(of=Contribution)
    )
    if author_id is None or author_id == reporter_id:
        raise ApiError(404, "contribution_not_found", "This contribution does not exist.")
    stored = session.scalar(
        insert(ContributionReport)
        .values(
            contribution_id=contribution_id,
            reporter_account_id=reporter_id,
            reason=reason,
            created_at=clock.now(),
        )
        .on_conflict_do_nothing(index_elements=["contribution_id", "reporter_account_id"])
        .returning(ContributionReport.id)
    )
    if stored is None:
        raise ApiError(409, "already_reported", "You already reported this contribution.")
    logger.info("contribution.reported id=%s reporter=%s", contribution_id, reporter_id)
