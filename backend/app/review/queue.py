"""Reading the owner's review queue: tabs, counts, author history and duplicate warnings.

Tabs (design O06): waiting = `in_review` plus `snoozed` rows whose `snoozed_until` has passed
(a snooze ends by itself, no job); snoozed = `snoozed` with `snoozed_until` still ahead; done =
the four decisions. Hidden rows are in no tab. A fixed number of statements whatever the rows.
"""

from datetime import datetime, time, timedelta

from sqlalchemy import ColumnElement, and_, case, exists, func, or_, select
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions import overview
from app.contributions.models import Contribution
from app.contributions.schemas import ContributionTopicRef
from app.core import clock
from app.core.i18n import Localized
from app.core.media import cover_url_or_none
from app.review import rules
from app.review.duplicates import PossibleDuplicate, possible_duplicates
from app.review.schemas import (
    DuplicateHint,
    ReviewAuthor,
    ReviewChecks,
    ReviewItem,
    ReviewQueue,
    ReviewTabCounts,
    Tab,
)
from app.review.track_record import TrackRecord, track_records
from app.roadmap_map.models import TopicLevel
from app.roadmaps.models import Path, Topic


def _is_waiting(now: datetime) -> ColumnElement[bool]:
    return or_(
        Contribution.status == "in_review",
        and_(Contribution.status == "snoozed", Contribution.snoozed_until <= now),
    )


def is_waiting_row(contribution: Contribution, now: datetime) -> bool:
    """The Python twin of `_is_waiting` for one loaded row."""
    if contribution.status == "in_review":
        return True
    return (
        contribution.status == "snoozed"
        and contribution.snoozed_until is not None
        and contribution.snoozed_until <= now
    )


def _is_snoozed(now: datetime) -> ColumnElement[bool]:
    return and_(Contribution.status == "snoozed", Contribution.snoozed_until > now)


def _is_done() -> ColumnElement[bool]:
    return Contribution.status.in_(rules.DECISION_STATUSES)


def waiting_since() -> ColumnElement[datetime]:
    """When the row started waiting: the author's resend, else the first send."""
    return func.coalesce(Contribution.resubmitted_at, Contribution.submitted_at)


def review_queue(
    session: Session, path_id: int, tab: Tab, limit: int, offset: int, viewer_id: int, now: datetime
) -> ReviewQueue:
    """The page of `tab` for the path, with counts, today's decisions and the average."""
    cover_url = _path_cover_url(session, path_id)
    counts = _counts(session, path_id, now)
    rows = _rows(session, path_id, tab, limit, offset, now)
    contributions = [row[0] for row in rows]
    records = track_records(session, {c.account_id for c in contributions})
    duplicates = possible_duplicates(session, contributions)
    items = [
        _item(row, cover_url, records[row[0].account_id], duplicates.get(row[0].id), viewer_id, now)
        for row in rows
    ]
    return ReviewQueue(
        items=items,
        total=getattr(counts, tab),
        limit=limit,
        offset=offset,
        counts=counts,
        decided_today=_decided_today(session, path_id),
        review_days=overview.review_days(session, path_id),
        target_review_days=rules.REVIEW_TARGET_DAYS,
    )


def _counts(session: Session, path_id: int, now: datetime) -> ReviewTabCounts:
    def tally(condition: ColumnElement[bool]) -> ColumnElement[int]:
        return func.count(case((condition, 1)))

    waiting, snoozed, done = session.execute(
        select(tally(_is_waiting(now)), tally(_is_snoozed(now)), tally(_is_done()))
        .select_from(Contribution)
        .join(Topic, Topic.id == Contribution.topic_id)
        .where(Topic.path_id == path_id, Contribution.hidden_at.is_(None))
    ).one()
    return ReviewTabCounts(waiting=waiting, snoozed=snoozed, done=done)


def _decided_today(session: Session, path_id: int) -> int:
    start = datetime.combine(clock.today(), time.min, tzinfo=clock.zone())
    end = datetime.combine(clock.today() + timedelta(days=1), time.min, tzinfo=clock.zone())
    return (
        session.scalar(
            select(func.count())
            .select_from(Contribution)
            .join(Topic, Topic.id == Contribution.topic_id)
            .where(
                Topic.path_id == path_id,
                Contribution.hidden_at.is_(None),
                _is_done(),
                Contribution.decided_at >= start,
                Contribution.decided_at < end,
            )
        )
        or 0
    )


def _rows(
    session: Session, path_id: int, tab: Tab, limit: int, offset: int, now: datetime
) -> list[tuple[Contribution, Topic, str, bool]]:
    """The page: contribution, topic, author name and whether the topic still offers the level."""
    offered = exists().where(
        TopicLevel.topic_id == Contribution.topic_id, TopicLevel.depth == Contribution.depth
    )
    condition, order = {
        "waiting": (_is_waiting(now), (waiting_since(), Contribution.id)),
        "snoozed": (_is_snoozed(now), (Contribution.snoozed_until, Contribution.id)),
        "done": (_is_done(), (Contribution.decided_at.desc(), Contribution.id.desc())),
    }[tab]
    result = session.execute(
        select(Contribution, Topic, Account.display_name, offered)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Account, Account.id == Contribution.account_id)
        .where(Topic.path_id == path_id, Contribution.hidden_at.is_(None), condition)
        .order_by(*order)
        .limit(limit)
        .offset(offset)
    ).all()
    return [(c, t, name, level) for c, t, name, level in result]


def _item(
    row: tuple[Contribution, Topic, str, bool],
    cover_url: str | None,
    record: TrackRecord,
    duplicate: PossibleDuplicate | None,
    viewer_id: int,
    now: datetime,
) -> ReviewItem:
    contribution, topic, author_name, level_offered = row
    return ReviewItem.model_validate(
        {
            "id": contribution.id,
            "status": contribution.status,
            "kind": contribution.kind,
            "title": contribution.title,
            "url": contribution.url,
            "reason": contribution.reason,
            "depth": contribution.depth,
            "topic": ContributionTopicRef(
                slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)
            ),
            "author": ReviewAuthor(
                name=author_name,
                accepted=record.accepted,
                decided=record.decided,
                trust=record.trust,
            ),
            "waiting_since": contribution.resubmitted_at or contribution.submitted_at,
            "decided_at": contribution.decided_at,
            "snoozed_until": contribution.snoozed_until,
            "note": contribution.reviewer_note,
            "cover_url": cover_url,
            "checks": ReviewChecks(
                secure_link=contribution.url.startswith("https://"),
                not_in_topic=duplicate is None,
                level_offered=level_offered,
            ),
            "possible_duplicate": None
            if duplicate is None
            else DuplicateHint(
                title=duplicate.title,
                author_name=duplicate.author_name,
                decided_at=duplicate.decided_at,
            ),
            "can_undo": can_undo(contribution, viewer_id, now),
        }
    )


def can_undo(contribution: Contribution, viewer_id: int, now: datetime) -> bool:
    """True when the caller made the row's last decision less than the undo window ago."""
    if contribution.reviewed_by_account_id != viewer_id:
        return False
    if contribution.status == "snoozed" and contribution.snoozed_until is not None:
        decided = contribution.snoozed_until - timedelta(days=rules.SNOOZE_DAYS)
    elif contribution.status in rules.DECISION_STATUSES and contribution.decided_at is not None:
        decided = contribution.decided_at
    else:
        return False
    return now - decided <= rules.UNDO_WINDOW


def _path_cover_url(session: Session, path_id: int) -> str | None:
    """The path's cover as a full URL (null when unset or invalid)."""
    path = session.execute(select(Path.slug, Path.cover_url).where(Path.id == path_id)).one()
    return cover_url_or_none(path.cover_url, f"path {path.slug}")


def item_for(
    session: Session, path_id: int, contribution_id: int, viewer_id: int, now: datetime
) -> ReviewItem:
    """One contribution of the path as a `ReviewItem` (after a decision or an undo)."""
    cover_url = _path_cover_url(session, path_id)
    offered = exists().where(
        TopicLevel.topic_id == Contribution.topic_id, TopicLevel.depth == Contribution.depth
    )
    contribution, topic, name, level = session.execute(
        select(Contribution, Topic, Account.display_name, offered)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Account, Account.id == Contribution.account_id)
        .where(Contribution.id == contribution_id, Topic.path_id == path_id)
    ).one()
    records = track_records(session, {contribution.account_id})
    duplicates = possible_duplicates(session, [contribution])
    return _item(
        (contribution, topic, name, level),
        cover_url,
        records[contribution.account_id],
        duplicates.get(contribution.id),
        viewer_id,
        now,
    )
