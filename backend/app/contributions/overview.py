"""Numbers around the accepted contributions: a path's overview and the Home "recent" list.

Definitions (design P13, P01): "top contributors" count accepted, not hidden contributions
decided in the rolling last 30 days on the app clock (a row exactly 30 days old counts, 31 days
does not), top 5 by count then name. `review_days` is the mean number of days from
`submitted_at` to `decided_at` over the path's decided, not hidden rows (any decision, so
`decided_at` set; in-review rows count in nothing), rounded half up, null with none.
Both reads use a fixed number of queries whatever the number of rows.
"""

from datetime import timedelta

from sqlalchemy import ColumnElement, Float, cast, extract, func, select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.community import live_path, owner_name
from app.contributions.models import Contribution
from app.contributions.schemas import (
    ContributionTopicRef,
    OverviewStats,
    PathOverview,
    RecentContribution,
    RecentContributions,
    TopContributor,
)
from app.core import clock
from app.core.i18n import Localized
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

Conditions = tuple[ColumnElement[bool], ...]
TOP_CONTRIBUTORS = 5
RECENT_WINDOW = timedelta(days=30)
SECONDS_PER_DAY = 86_400


def path_overview(session: Session, path_slug: str) -> PathOverview | None:
    """The overview of a live path; None when it is unknown, draft or coming soon."""
    path = live_path(session, path_slug)
    if path is None:
        return None
    accepted_here = (
        Topic.path_id == path.id,
        Contribution.status == "accepted",
        Contribution.hidden_at.is_(None),
    )
    return PathOverview(
        owner_name=owner_name(path),
        stats=OverviewStats(
            accepted=_accepted_count(session, accepted_here),
            contributors=_contributor_count(session, accepted_here),
            review_days=review_days(session, path.id),
        ),
        top_contributors=_top_contributors(session, accepted_here),
        topics=_topics_with_contributions(session, accepted_here),
    )


def _accepted_count(session: Session, accepted_here: Conditions) -> int:
    query = select(func.count()).select_from(Contribution).join(Topic).where(*accepted_here)
    return session.scalar(query) or 0


def _contributor_count(session: Session, accepted_here: Conditions) -> int:
    query = (
        select(func.count(func.distinct(Contribution.account_id)))
        .select_from(Contribution)
        .join(Topic)
        .where(*accepted_here)
    )
    return session.scalar(query) or 0


def review_days(session: Session, path_id: int) -> int | None:
    """The path's average days from sending to deciding (rounded half up), None with none."""
    seconds = func.avg(
        cast(extract("epoch", Contribution.decided_at - Contribution.submitted_at), Float)
    )
    mean = session.scalar(
        select(seconds)
        .select_from(Contribution)
        .join(Topic)
        .where(
            Topic.path_id == path_id,
            Contribution.decided_at.is_not(None),
            Contribution.hidden_at.is_(None),
        )
    )
    if mean is None:
        return None
    return int(mean / SECONDS_PER_DAY + 0.5)


def _top_contributors(session: Session, accepted_here: Conditions) -> list[TopContributor]:
    since = clock.now() - RECENT_WINDOW
    count = func.count(Contribution.id)
    top = session.execute(
        select(Contribution.account_id, Account.display_name, count)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Account, Account.id == Contribution.account_id)
        .where(*accepted_here, Contribution.decided_at >= since)
        .group_by(Contribution.account_id, Account.display_name)
        .order_by(count.desc(), Account.display_name, Contribution.account_id)
        .limit(TOP_CONTRIBUTORS)
    ).all()
    if not top:
        return []
    helped = session.execute(
        select(Contribution.account_id, Topic.title_ar, Topic.title_en)
        .join(Topic, Topic.id == Contribution.topic_id)
        .where(
            *accepted_here,
            Contribution.decided_at >= since,
            Contribution.account_id.in_([row[0] for row in top]),
        )
        .group_by(Contribution.account_id, Topic.id, Topic.title_ar, Topic.title_en)
        .order_by(Topic.step, Topic.step_position)
    ).all()
    titles: dict[int, list[Localized]] = {account_id: [] for account_id, _, _ in top}
    for account_id, title_ar, title_en in helped:
        titles[account_id].append(Localized(ar=title_ar, en=title_en))
    return [
        TopContributor(name=name, count=total, topics=titles[account_id])
        for account_id, name, total in top
    ]


def _topics_with_contributions(
    session: Session, accepted_here: Conditions
) -> list[ContributionTopicRef]:
    rows = session.execute(
        select(Topic.slug, Topic.title_ar, Topic.title_en)
        .where(Topic.id.in_(select(Contribution.topic_id).join(Topic).where(*accepted_here)))
        .order_by(Topic.step, Topic.step_position)
    ).all()
    return [ContributionTopicRef(slug=slug, title=Localized(ar=ar, en=en)) for slug, ar, en in rows]


def recent_accepted(session: Session, limit: int) -> RecentContributions:
    """The latest accepted, not hidden contributions across live paths, newest decision first."""
    visible = (
        Path.status == "live",
        Contribution.status == "accepted",
        Contribution.hidden_at.is_(None),
    )
    total = session.scalar(
        select(func.count()).select_from(Contribution).join(Topic).join(Path).where(*visible)
    )
    rows = session.execute(
        select(Contribution, Topic, Path, Account.display_name, Trainer)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .join(Account, Account.id == Contribution.account_id)
        .outerjoin(Trainer, Trainer.id == Path.owner_id)
        .where(*visible)
        .order_by(Contribution.decided_at.desc(), Contribution.id.desc())
        .limit(limit)
    ).all()
    items = [
        RecentContribution(
            author_name=author,
            kind=contribution.kind,
            title=contribution.title,
            topic=Localized(ar=topic.title_ar, en=topic.title_en),
            path_slug=path.slug,
            path_title=Localized(ar=path.title_ar, en=path.title_en),
            depth=contribution.depth,
            decided_at=contribution.decided_at,
            owner_name=None if owner is None else Localized(ar=owner.name_ar, en=owner.name_en),
        )
        for contribution, topic, path, author, owner in rows
    ]
    return RecentContributions(items=items, total_accepted=total or 0)
