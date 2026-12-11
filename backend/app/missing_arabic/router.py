"""`GET /api/missing-arabic` (public, read only): the English-only resources of live paths."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.missing_arabic import service
from app.missing_arabic.schemas import MissingArabicItem
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["missing-arabic"], dependencies=[Depends(public)])


@router.get("/missing-arabic")
def list_missing_arabic(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    path: Annotated[str | None, Query(min_length=1, max_length=64, pattern=SLUG_PATTERN)] = None,
) -> Page[MissingArabicItem]:
    """The resources written only in English, in route order, paginated; `path` keeps one path."""
    return service.list_missing_arabic(session, page, path)
