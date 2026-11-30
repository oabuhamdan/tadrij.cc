"""Catalogue endpoint: `GET /api/paths` (public, read only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.roadmaps import service
from app.roadmaps.schemas import PathCard
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["roadmaps"], dependencies=[Depends(public)])


@router.get("/paths")
def list_paths(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    field: Annotated[str | None, Query(min_length=1, max_length=64, pattern=SLUG_PATTERN)] = None,
) -> Page[PathCard]:
    """The live and coming-soon paths, optionally of one field, live first, paginated."""
    return service.list_path_cards(session, page, field)
