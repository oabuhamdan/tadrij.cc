"""Sending a suggestion: the rules a new contribution must pass, and the form's target lists."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.models import Contribution
from app.contributions.schemas import (
    ContributionIn,
    MyContribution,
    PathRef,
    TargetPath,
    TargetTopic,
    TopicRef,
)
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.roadmap_map.models import TopicLevel
from app.roadmaps.models import Path, Topic

MAX_OPEN_CONTRIBUTIONS = 20
COUNTED_AS_OPEN = ("in_review", "changes_requested", "snoozed")
OPEN_LINK_INDEX = "uq_contributions_open_url"
NOTE_SHOWN_FOR = frozenset({"accepted", "changes_requested", "declined", "duplicate"})


def submit(
    session: Session, account_id: int, path_slug: str, topic_slug: str, form: ContributionIn
) -> MyContribution:
    """Store a new `in_review` contribution of the account for one level of a topic.

    Rules: the topic is a `topic` stop of a live path and has the level (422
    `level_not_available`); an account holds at most 20 open contributions (409
    `too_many_open`), counted under a lock on the account row so two parallel sends cannot pass
    the cap together; one open link per topic level (409 `duplicate_contribution`), enforced by
    the unique partial index so the race is closed in the database.
    """
    path, topic = _live_topic(session, path_slug, topic_slug)
    levels = session.scalar(
        select(func.count()).select_from(TopicLevel).where(TopicLevel.topic_id == topic.id)
    )
    if form.depth > (levels or 0):
        raise ApiError(
            422, "level_not_available", "This topic has no such level.", {"depth": "invalid_choice"}
        )
    _lock_account(session, account_id)
    if _open_count(session, account_id) >= MAX_OPEN_CONTRIBUTIONS:
        raise ApiError(
            409,
            "too_many_open",
            "Wait for your open suggestions to be reviewed before sending more.",
        )
    contribution = Contribution(
        account_id=account_id,
        topic_id=topic.id,
        depth=form.depth,
        kind=form.kind,
        title=form.title,
        url=form.url,
        reason=form.reason,
        status="in_review",
        submitted_at=clock.now(),
    )
    _insert_unless_duplicate(session, contribution)
    return my_contribution(contribution, path, topic)


def targets(session: Session) -> list[TargetPath]:
    """Live paths with their `topic` stops and levels, in route order, from three queries."""
    paths = list(
        session.scalars(
            select(Path).where(Path.status == "live").order_by(Path.display_order, Path.slug)
        )
    )
    topics = list(
        session.scalars(
            select(Topic)
            .where(Topic.path_id.in_([p.id for p in paths]), Topic.kind == "topic")
            .order_by(Topic.step, Topic.step_position)
        )
    )
    depths = _depths_by_topic(session, [t.id for t in topics])
    return [
        TargetPath(
            slug=path.slug,
            title=Localized(ar=path.title_ar, en=path.title_en),
            topics=[
                TargetTopic(
                    slug=topic.slug,
                    title=Localized(ar=topic.title_ar, en=topic.title_en),
                    available_levels=depths.get(topic.id, []),
                )
                for topic in topics
                if topic.path_id == path.id and depths.get(topic.id)
            ],
        )
        for path in paths
    ]


def my_contribution(contribution: Contribution, path: Path, topic: Topic) -> MyContribution:
    """The author's view of a contribution; the note is shown only for a decision or request."""
    shown = contribution.status in NOTE_SHOWN_FOR
    return MyContribution(
        id=contribution.id,
        status=contribution.status,
        kind=contribution.kind,
        title=contribution.title,
        url=contribution.url,
        reason=contribution.reason,
        topic=TopicRef(slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)),
        path=PathRef(slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en)),
        depth=contribution.depth,
        note=contribution.reviewer_note if shown else None,
        submitted_at=contribution.submitted_at,
        decided_at=contribution.decided_at,
        resubmitted_at=contribution.resubmitted_at,
        useful_count=contribution.useful_count,
        can_resend=contribution.status == "changes_requested",
    )


def _live_topic(session: Session, path_slug: str, topic_slug: str) -> tuple[Path, Topic]:
    path = session.scalars(
        select(Path).where(Path.slug == path_slug, Path.status == "live")
    ).one_or_none()
    if path is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    topic = session.scalars(
        select(Topic).where(
            Topic.path_id == path.id, Topic.slug == topic_slug, Topic.kind == "topic"
        )
    ).one_or_none()
    if topic is None:
        raise ApiError(404, "topic_not_found", "This topic does not exist.")
    return path, topic


def _lock_account(session: Session, account_id: int) -> None:
    """Serialise one account's sends: a second send waits here until the first commits."""
    session.execute(select(Account.id).where(Account.id == account_id).with_for_update())


def _open_count(session: Session, account_id: int) -> int:
    return (
        session.scalar(
            select(func.count())
            .select_from(Contribution)
            .where(Contribution.account_id == account_id, Contribution.status.in_(COUNTED_AS_OPEN))
        )
        or 0
    )


def _insert_unless_duplicate(session: Session, contribution: Contribution) -> None:
    """Insert in a savepoint; the open-link unique index turns a duplicate into a 409."""
    try:
        with session.begin_nested():
            session.add(contribution)
            session.flush()
    except IntegrityError as error:
        if OPEN_LINK_INDEX not in str(error.orig):
            raise
        raise ApiError(
            409,
            "duplicate_contribution",
            "This link is already suggested for this topic level.",
            {"url": "duplicate"},
        ) from None


def _depths_by_topic(session: Session, topic_ids: list[int]) -> dict[int, list[int]]:
    rows = session.execute(
        select(TopicLevel.topic_id, TopicLevel.depth)
        .where(TopicLevel.topic_id.in_(topic_ids))
        .order_by(TopicLevel.depth)
    )
    depths: dict[int, list[int]] = {}
    for topic_id, depth in rows:
        depths.setdefault(topic_id, []).append(depth)
    return depths
