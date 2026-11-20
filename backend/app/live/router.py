"""Live training endpoints (public, read only): sessions, the path facet and the `.ics` file."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.live import service
from app.live.schemas import Language, LiveSessionCard, PathRef, When
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["live"], dependencies=[Depends(public)])

SlugFilter = Annotated[str | None, Query(max_length=64, pattern=SLUG_PATTERN)]


@router.get("/live/sessions")
def list_sessions(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    when: Annotated[When, Query()] = "upcoming",
    path: SlugFilter = None,
    trainer: SlugFilter = None,
) -> Page[LiveSessionCard]:
    """Upcoming (not yet ended) or past sessions with a recording; filter by path or trainer."""
    return service.list_sessions(session, when, path, trainer, page)


@router.get("/live/paths")
def list_session_paths(session: SessionDep) -> list[PathRef]:
    """The live paths that have sessions, for the path filter chips."""
    return service.list_session_paths(session)


@router.get(
    "/live/sessions/{slug}/calendar.ics",
    response_class=Response,
    responses={200: {"content": {"text/calendar": {}}}},
)
def session_calendar_file(
    session: SessionDep, slug: str, lang: Annotated[Language, Query()] = "en"
) -> Response:
    """Download one session as a calendar file; an unknown or malformed slug is 404."""
    body = service.session_calendar_file(session, slug, lang)
    return Response(
        content=body,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{slug}.ics"',
            "X-Content-Type-Options": "nosniff",
        },
    )
