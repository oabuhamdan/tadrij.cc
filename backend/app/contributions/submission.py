"""Sending a suggestion: the rules a new contribution must pass, and the form's target lists."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.contributions.community import trainer_name
from app.contributions.models import Contribution
from app.contributions.schemas import (
    ContributionCounts,
    ContributionEdit,
    ContributionIn,
    ContributionPathRef,
    ContributionTopicRef,
    MyContribution,
    MyContributionsPage,
    TargetPath,
    TargetTopic,
)
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.pagination import PageParams
from app.roadmap_map.models import TopicLevel
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

MAX_OPEN_CONTRIBUTIONS = 20
COUNTED_AS_OPEN = ("in_review", "changes_requested", "snoozed")
OPEN_LINK_INDEX = "uq_contributions_open_url"
StatusFilter = Literal["all", "in_review", "accepted", "changes_requested"]
IN_REVIEW_GROUP = ("in_review", "snoozed")  # the author is not told about a snooze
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
    return my_contribution(contribution, path, topic, _owner(session, path))


def my_contributions(
    session: Session, account_id: int, status: StatusFilter, page: PageParams
) -> MyContributionsPage:
    """The account's own contributions, newest first, in a fixed number of queries.

    Visible states: every one, hidden rows included (hiding only removes a row from the public
    pages) with the raw status; the reviewer note only where `NOTE_SHOWN_FOR` says. `counts`
    ignore the `status` filter. Editable state: `changes_requested` and not hidden (`can_resend`).
    """
    counts = _counts(session, account_id)
    query = (
        select(Contribution, Topic, Path, Trainer)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .outerjoin(Trainer, Trainer.id == Path.owner_id)
        .where(Contribution.account_id == account_id)
    )
    if status != "all":
        statuses = IN_REVIEW_GROUP if status == "in_review" else (status,)
        query = query.where(Contribution.status.in_(statuses))
    rows = session.execute(
        query.order_by(Contribution.submitted_at.desc(), Contribution.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return MyContributionsPage(
        items=[my_contribution(c, path, topic, owner) for c, topic, path, owner in rows],
        total=getattr(counts, status),
        limit=page.limit,
        offset=page.offset,
        counts=counts,
    )


def resend(
    session: Session, account_id: int, contribution_id: int, edit: ContributionEdit | None
) -> MyContribution:
    """Send a `changes_requested` contribution of the account back to `in_review`.

    Only the author's own row is found (else 404 `contribution_not_found`, so another
    account's id is not revealed) and only in `changes_requested`, not hidden (else 409
    `not_editable`); the row is locked while it is checked so two resends cannot both
    pass. Edited fields are stored (they passed the submit rules in `ContributionEdit`; a
    link already open for the topic level is 409 `duplicate_contribution`, the row itself
    excluded by the index); the reviewer note and decision date are cleared and
    `resubmitted_at` is set.
    """
    contribution = session.scalars(
        select(Contribution)
        .where(Contribution.id == contribution_id, Contribution.account_id == account_id)
        .with_for_update()
    ).one_or_none()
    if contribution is None:
        raise ApiError(404, "contribution_not_found", "This contribution does not exist.")
    if not _is_editable(contribution):
        raise ApiError(
            409, "not_editable", "Only a suggestion with requested changes can be sent again."
        )
    for field, value in (edit.model_dump(exclude_none=True) if edit else {}).items():
        setattr(contribution, field, value)
    contribution.status = "in_review"
    contribution.reviewer_note = None
    contribution.decided_at = None
    contribution.resubmitted_at = clock.now()
    _flush_unless_duplicate(session)
    topic = session.get_one(Topic, contribution.topic_id)
    path = session.get_one(Path, topic.path_id)
    return my_contribution(contribution, path, topic, _owner(session, path))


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


def _owner(session: Session, path: Path) -> Trainer | None:
    """The path's owner (a trainer), if it has one."""
    return None if path.owner_id is None else session.get(Trainer, path.owner_id)


def my_contribution(
    contribution: Contribution, path: Path, topic: Topic, owner: Trainer | None
) -> MyContribution:
    """The author's view of a contribution; the note is shown only for a decision or request."""
    shown = contribution.status in NOTE_SHOWN_FOR
    return MyContribution(
        id=contribution.id,
        status=contribution.status,
        kind=contribution.kind,
        title=contribution.title,
        url=contribution.url,
        reason=contribution.reason,
        topic=ContributionTopicRef(
            slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)
        ),
        path=ContributionPathRef(
            slug=path.slug,
            title=Localized(ar=path.title_ar, en=path.title_en),
            owner_name=trainer_name(owner),
        ),
        depth=contribution.depth,
        note=contribution.reviewer_note if shown else None,
        submitted_at=contribution.submitted_at,
        decided_at=contribution.decided_at,
        resubmitted_at=contribution.resubmitted_at,
        useful_count=contribution.useful_count,
        can_resend=_is_editable(contribution),
    )


def _is_editable(contribution: Contribution) -> bool:
    """Only a `changes_requested` row an admin has not hidden can be edited and resent."""
    return contribution.status == "changes_requested" and contribution.hidden_at is None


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


def _counts(session: Session, account_id: int) -> ContributionCounts:
    rows = session.execute(
        select(Contribution.status, func.count())
        .where(Contribution.account_id == account_id)
        .group_by(Contribution.status)
    )
    by_status = {status: count for status, count in rows}
    return ContributionCounts(
        all=sum(by_status.values()),
        in_review=sum(by_status.get(s, 0) for s in IN_REVIEW_GROUP),
        accepted=by_status.get("accepted", 0),
        changes_requested=by_status.get("changes_requested", 0),
    )


def _insert_unless_duplicate(session: Session, contribution: Contribution) -> None:
    """Insert in a savepoint; the open-link unique index turns a duplicate into a 409."""
    with _duplicate_link_is_409(session):
        session.add(contribution)


def _flush_unless_duplicate(session: Session) -> None:
    """Write pending edits in a savepoint; a link already open for the level is a 409."""
    with _duplicate_link_is_409(session):
        pass


@contextmanager
def _duplicate_link_is_409(session: Session) -> Iterator[None]:
    """Run a write in a savepoint, flushing at the end; the open-link index becomes a 409."""
    try:
        with session.begin_nested():
            yield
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
