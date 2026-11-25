"""Live training endpoints: public reads, and registration for signed-in students."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import AwareDatetime

from app.auth import sessions
from app.auth.policies import CurrentAccount, CurrentAccountDep
from app.core import clock
from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.live import service
from app.live.schemas import (
    CalendarWindow,
    Language,
    LivePathRef,
    LiveSessionCard,
    LiveSessionDetail,
    RegistrationState,
    When,
)
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["live"])

SlugFilter = Annotated[str | None, Query(max_length=64, pattern=SLUG_PATTERN)]


@router.get("/live/sessions", dependencies=[Depends(public)])
def list_sessions(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    when: Annotated[When, Query()] = "upcoming",
    path: SlugFilter = None,
    trainer: SlugFilter = None,
) -> Page[LiveSessionCard]:
    """Upcoming (not yet ended) or past sessions with a recording; filter by path or trainer."""
    return service.list_sessions(session, when, path, trainer, page)


@router.get("/live/calendar", dependencies=[Depends(public)])
def calendar(
    session: SessionDep,
    start: Annotated[AwareDatetime, Query(alias="from")],
    end: Annotated[AwareDatetime, Query(alias="to")],
) -> CalendarWindow:
    """Sessions starting in the instant window [from, to), at most 62 days; no private URLs."""
    return CalendarWindow(items=service.list_calendar(session, start, end))


@router.get("/live/paths", dependencies=[Depends(public)])
def list_session_paths(session: SessionDep) -> list[LivePathRef]:
    """The live paths that have sessions, for the path filter chips."""
    return service.list_session_paths(session)


@router.get(
    "/live/sessions/{slug}/calendar.ics",
    dependencies=[Depends(public)],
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


def _optional_viewer(request: Request, session: SessionDep) -> CurrentAccount | None:
    """The signed-in account, or None for a visitor, an expired or a garbage cookie."""
    account = sessions.account_for(session, request)
    if account is None:
        return None
    return CurrentAccount(id=account.id, display_name=account.display_name, roles=account.roles)


ViewerDep = Annotated[CurrentAccount | None, Depends(_optional_viewer)]


@router.get("/live/sessions/{slug}", dependencies=[Depends(public)])
def get_session(session: SessionDep, slug: str, viewer: ViewerDep) -> LiveSessionDetail:
    """One session page; the join link only for the registered viewer inside the window."""
    return service.get_session_detail(session, slug, viewer, clock.now())


@router.put("/live/sessions/{slug}/registration", responses={201: {"model": RegistrationState}})
def register(
    session: SessionDep, slug: str, account: CurrentAccountDep, response: Response
) -> RegistrationState:
    """Register the signed-in student: 201 the first time, 200 after; 409 once ended."""
    state, created = service.register(session, slug, account.id, clock.now())
    response.status_code = 201 if created else 200
    return state


@router.delete("/live/sessions/{slug}/registration", status_code=204)
def unregister(session: SessionDep, slug: str, account: CurrentAccountDep) -> Response:
    """Cancel the signed-in student's own registration (idempotent); 409 once ended."""
    service.unregister(session, slug, account.id, clock.now())
    return Response(status_code=204)
