"""Reading the accepted contributions of a path: who may see which rows, in which order."""

import logging
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.auth.models import Account
from app.contributions.models import Contribution, ContributionVote
from app.contributions.schemas import CommunityContribution, CommunityPage, ContributionTopicRef
from app.core.i18n import Localized
from app.core.media import InvalidUserUrlError, cover_url_or_none, validate_user_url
from app.core.pagination import PageParams
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

logger = logging.getLogger(__name__)


def list_accepted(
    session: Session,
    path_slug: str,
    topic_slug: str | None,
    depth: int | None,
    page: PageParams,
    viewer_id: int | None,
) -> CommunityPage | None:
    """Accepted, not hidden contributions of a live path, newest decision first; None when
    the path is unknown, draft or coming soon (one 404 for all, nothing leaks).

    A stored link that no longer passes the https check is dropped and logged by id. Three
    queries (path, page and count, the viewer's votes) whatever the number of rows.
    """
    path = live_path(session, path_slug)
    if path is None:
        return None
    visible = [
        Topic.path_id == path.id,
        Contribution.status == "accepted",
        Contribution.hidden_at.is_(None),
    ]
    if topic_slug is not None:
        visible.append(Topic.slug == topic_slug)
    if depth is not None:
        visible.append(Contribution.depth == depth)
    total = session.scalar(
        select(func.count()).select_from(Contribution).join(Topic).where(*visible)
    )
    rows = session.execute(
        select(Contribution, Topic, Account.display_name)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Account, Account.id == Contribution.account_id)
        .where(*visible)
        .order_by(Contribution.decided_at.desc(), Contribution.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    voted = _voted_ids(session, viewer_id, [row[0].id for row in rows])
    items = [
        item
        for contribution, topic, author in rows
        if (item := _item(contribution, topic, author, path, viewer_id, voted)) is not None
    ]
    return CommunityPage(
        items=items,
        total=total or 0,
        limit=page.limit,
        offset=page.offset,
        owner_name=owner_name(path),
    )


def live_path(session: Session, slug: str) -> Path | None:
    """The live path with this slug and its owner, or None."""
    return session.scalars(
        select(Path).options(joinedload(Path.owner)).where(Path.slug == slug, Path.status == "live")
    ).one_or_none()


def owner_name(path: Path) -> Localized | None:
    """The path owner's public name, or None without an owner or when unlisted."""
    return trainer_name(path.owner)


def trainer_name(trainer: Trainer | None) -> Localized | None:
    """A trainer's name in both languages; None for no trainer or an unlisted one (ADR 0018)."""
    if trainer is None or not trainer.listed:
        return None
    return Localized(ar=trainer.name_ar, en=trainer.name_en)


def _voted_ids(session: Session, viewer_id: int | None, ids: Sequence[int]) -> set[int]:
    """Which of `ids` the viewer marked useful, in one query (none for a visitor)."""
    if viewer_id is None or not ids:
        return set()
    return set(
        session.scalars(
            select(ContributionVote.contribution_id).where(
                ContributionVote.account_id == viewer_id,
                ContributionVote.contribution_id.in_(ids),
            )
        )
    )


def _item(
    contribution: Contribution,
    topic: Topic,
    author_name: str,
    path: Path,
    viewer_id: int | None,
    voted: set[int],
) -> CommunityContribution | None:
    """One public row, or None when its stored link is no longer a valid https link."""
    try:
        url = validate_user_url(contribution.url)
    except InvalidUserUrlError:
        logger.warning("contribution %s has an invalid url", contribution.id)
        return None
    if contribution.decided_at is None:
        return None  # unreachable: `decided_has_date` guarantees it for accepted rows
    return CommunityContribution(
        id=contribution.id,
        kind=contribution.kind,
        title=contribution.title,
        url=url,
        note=contribution.reviewer_note,
        depth=contribution.depth,
        topic=ContributionTopicRef(
            slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)
        ),
        author_name=author_name,
        decided_at=contribution.decided_at,
        useful_count=contribution.useful_count,
        voted=contribution.id in voted,
        mine=contribution.account_id == viewer_id,
        cover_url=cover_url_or_none(path.cover_url, f"path {path.slug}"),
    )
