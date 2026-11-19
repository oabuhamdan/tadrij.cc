"""Catalogue endpoint: `GET /api/paths` (public, read only)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.roadmaps import service
from app.roadmaps.schemas import PathCard

router = APIRouter(tags=["roadmaps"], dependencies=[Depends(public)])


@router.get("/paths")
def list_paths(session: SessionDep, page: Annotated[PageParams, Depends()]) -> Page[PathCard]:
    """The live and coming-soon paths, live first, paginated."""
    return service.list_path_cards(session, page)
