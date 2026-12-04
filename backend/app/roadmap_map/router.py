"""Map endpoint: `GET /api/paths/{slug}/map` (public, read only)."""

import re

from fastapi import APIRouter, Depends

from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.onboarding.schemas import Depth
from app.roadmap_map import service
from app.roadmap_map.schemas import PathMap, TopicDetail
from app.roadmap_map.service import TopicMissing
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["roadmap-map"], dependencies=[Depends(public)])

_SLUG = re.compile(SLUG_PATTERN)
MAX_SLUG_LENGTH = 64


@router.get("/paths/{slug}/map")
def get_path_map(slug: str, session: SessionDep, depth: Depth | None = None) -> PathMap:
    """The map of a live path (at one depth when `depth` is given); a malformed, unknown, draft
    or coming-soon slug is one 404."""
    path_map = None
    if _well_formed(slug):
        path_map = service.get_path_map(session, slug, None if depth is None else depth.number)
    if path_map is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    return path_map


def _well_formed(slug: str) -> bool:
    """True for 1..64 characters of the slug pattern."""
    return len(slug) <= MAX_SLUG_LENGTH and bool(_SLUG.fullmatch(slug))


@router.get("/paths/{slug}/topics/{topic_slug}")
def get_topic(slug: str, topic_slug: str, session: SessionDep) -> TopicDetail:
    """A topic's panel content; 404 `path_not_found` or `topic_not_found` (malformed counts)."""
    detail = None
    if _well_formed(slug):
        wanted = topic_slug if _well_formed(topic_slug) else ""  # "" never matches a topic
        detail = service.get_topic_detail(session, slug, wanted)
    if detail is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    if isinstance(detail, TopicMissing):
        raise ApiError(404, "topic_not_found", "This topic does not exist.")
    return detail
