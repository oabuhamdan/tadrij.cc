"""Which resources are English only and where they sit (public, live paths only)."""

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.i18n import Localized
from app.core.media import InvalidUserUrlError, validate_user_url
from app.core.pagination import Page, PageParams
from app.missing_arabic.schemas import (
    MissingArabicItem,
    MissingPathRef,
    MissingResource,
    MissingTopicRef,
)
from app.roadmap_map.models import Resource, TopicLevel
from app.roadmap_map.service import DEPTH_NAMES
from app.roadmaps.models import Path, Topic

logger = logging.getLogger(__name__)

_ENGLISH_ONLY_IN_LIVE_PATHS = (
    Resource.language == "en",
    Path.status == "live",
    Topic.kind == "topic",
)


def list_missing_arabic(
    session: Session, page: PageParams, path_slug: str | None = None
) -> Page[MissingArabicItem]:
    """One page of English-only resources, ordered by path, route position, depth, position.

    Two statements whatever the page size: the count and the joined rows. Only `live` paths
    are listed (design note: draft and coming-soon paths are not public); `path_slug` keeps
    one path.
    """
    joined = (
        Resource.level_id == TopicLevel.id,
        TopicLevel.topic_id == Topic.id,
        Topic.path_id == Path.id,
    )
    wanted = (*_ENGLISH_ONLY_IN_LIVE_PATHS, *([Path.slug == path_slug] if path_slug else []))
    total = (
        session.scalar(
            select(func.count())
            .select_from(Resource, TopicLevel, Topic, Path)
            .where(*joined, *wanted)
        )
        or 0
    )
    rows = session.execute(
        select(Resource, TopicLevel.depth, Topic, Path)
        .where(*joined, *wanted)
        .order_by(
            Path.display_order,
            Path.slug,
            Topic.step,
            Topic.step_position,
            TopicLevel.depth,
            Resource.position,
        )
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    return Page[MissingArabicItem](
        items=[_item(resource, depth, topic, path) for resource, depth, topic, path in rows],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


def _item(resource: Resource, depth: int, topic: Topic, path: Path) -> MissingArabicItem:
    return MissingArabicItem(
        path=MissingPathRef(slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en)),
        topic=MissingTopicRef(
            slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)
        ),
        depth=DEPTH_NAMES[depth - 1],
        resource=MissingResource(
            kind=resource.kind,
            title=Localized(ar=resource.title_ar, en=resource.title_en),
            url=_safe_url(resource),
        ),
    )


def _safe_url(resource: Resource) -> str | None:
    """The validated https url; a bad stored one is dropped and logged by resource id only."""
    if resource.url is None:
        return None
    try:
        return validate_user_url(resource.url)
    except InvalidUserUrlError:
        logger.warning("resource %s has an invalid stored url", resource.id)
        return None
