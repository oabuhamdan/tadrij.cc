"""Catalogue rules: which paths the public sees, in what order, and what each card shows."""

import logging

from sqlalchemy import ColumnElement, case, func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.i18n import Localized
from app.core.media import InvalidMediaError, cover_url_or_none, media_url
from app.core.pagination import Page, PageParams
from app.fields.models import Field
from app.fields.service import field_ref
from app.roadmaps.models import Path, Topic
from app.roadmaps.schemas import Hours, Owner, PathCard, Step, StopTopic
from app.trainers.models import Trainer

logger = logging.getLogger(__name__)

PUBLIC_STATUSES = ("live", "coming_soon")


def list_path_cards(
    session: Session, page: PageParams, field_slug: str | None = None
) -> Page[PathCard]:
    """One page of the catalogue: decides visibility, order and what a coming-soon card shows.

    Drafts are never listed; live paths come first, then the team's `display_order`, then slug.
    A coming-soon card carries no audience, hours or owner even if its row has them, so an
    unopened path never shows made-up numbers (spec "Feature 1"). It also decides the stops shown:
    only topics of kind `topic`, grouped by step, none while coming soon. Owners and stops load
    in one query each for the whole page. A field filter that names no field gives an empty page.
    """
    wanted: list[ColumnElement[bool]] = [Path.status.in_(PUBLIC_STATUSES)]
    if field_slug is not None:
        wanted.append(Field.slug == field_slug)
    total = (
        session.scalar(select(func.count()).select_from(Path).join(Path.field).where(*wanted)) or 0
    )
    live_first = case((Path.status == "live", 0), else_=1)
    paths = session.scalars(
        select(Path)
        .join(Path.field)
        .where(*wanted)
        .options(selectinload(Path.owner), joinedload(Path.field))
        .order_by(live_first, Path.display_order, Path.slug)
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    stops = _stops_by_path(session, [path.id for path in paths])
    return Page[PathCard](
        items=[_card(path, stops.get(path.id, [])) for path in paths],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


def _stops_by_path(session: Session, path_ids: list[int]) -> dict[int, list[Topic]]:
    """The stops (kind `topic`) of the given paths in route order, from one query."""
    topics = session.scalars(
        select(Topic)
        .where(Topic.path_id.in_(path_ids), Topic.kind == "topic")
        .order_by(Topic.path_id, Topic.step, Topic.step_position)
    ).all()
    by_path: dict[int, list[Topic]] = {}
    for topic in topics:
        by_path.setdefault(topic.path_id, []).append(topic)
    return by_path


def _steps(topics: list[Topic]) -> list[Step]:
    """Group ordered topics by step; alternatives after a fork share one step."""
    steps: list[Step] = []
    last_step = None
    for topic in topics:
        stop = StopTopic(
            slug=topic.slug,
            short_title=Localized(ar=topic.short_title_ar, en=topic.short_title_en),
        )
        if topic.step == last_step:
            steps[-1].topics.append(stop)
        else:
            steps.append(Step(topics=[stop]))
            last_step = topic.step
    return steps


def _card(path: Path, topics: list[Topic]) -> PathCard:
    is_live = path.status == "live"
    return PathCard(
        slug=path.slug,
        title=Localized(ar=path.title_ar, en=path.title_en),
        summary=Localized(ar=path.summary_ar, en=path.summary_en),
        status="live" if is_live else "coming_soon",
        field=field_ref(path.field),
        audience=path.audience if is_live else None,
        cover_url=cover_url_or_none(path.cover_url, f"path {path.slug}"),
        hours=_hours(path) if is_live else None,
        owner=_owner(path.owner) if is_live and path.owner and path.owner.listed else None,
        stop_count=len(topics) if is_live else 0,
        steps=_steps(topics) if is_live else [],
    )


def _hours(path: Path) -> Hours | None:
    """The time per depth; `hours_grow_with_depth` keeps the three set or null together."""
    essentials, practitioner, mastery = (
        path.hours_essentials,
        path.hours_practitioner,
        path.hours_mastery,
    )
    if essentials is None or practitioner is None or mastery is None:
        return None
    return Hours(essentials=essentials, practitioner=practitioner, mastery=mastery)


def _owner(trainer: Trainer) -> Owner:
    return Owner(
        slug=trainer.slug,
        name=Localized(ar=trainer.name_ar, en=trainer.name_en),
        portrait=trainer.portrait,
        photo_url=_photo_url(trainer),
    )


def _photo_url(trainer: Trainer) -> str | None:
    """The photo as a full URL; a stored value that is not valid is dropped and logged by slug."""
    if trainer.photo is None:
        return None
    try:
        return media_url(trainer.photo)
    except InvalidMediaError:
        logger.warning("trainer %s photo is not a valid media value", trainer.slug)
        return None
