"""Map endpoint: `GET /api/paths/{slug}/map` (public, read only)."""

import re

from fastapi import APIRouter, Depends

from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.roadmap_map import service
from app.roadmap_map.schemas import PathMap
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["roadmap-map"], dependencies=[Depends(public)])

_SLUG = re.compile(SLUG_PATTERN)
MAX_SLUG_LENGTH = 64


@router.get("/paths/{slug}/map")
def get_path_map(slug: str, session: SessionDep) -> PathMap:
    """The map of a live path; a malformed, unknown, draft or coming-soon slug is one 404."""
    path_map = None
    if len(slug) <= MAX_SLUG_LENGTH and _SLUG.fullmatch(slug):
        path_map = service.get_path_map(session, slug)
    if path_map is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    return path_map
