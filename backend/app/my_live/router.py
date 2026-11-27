"""`/api/me/live/*` and `/api/me/badges`: the signed-in student's live sessions (HTTP only)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.policies import CurrentAccountDep
from app.core.db import SessionDep
from app.core.pagination import PageParams
from app.my_live import service
from app.my_live.schemas import MyLiveSessionsPage, StudentBadges

router = APIRouter(tags=["my-live"])


@router.get("/me/live/registrations")
def registrations(
    session: SessionDep, account: CurrentAccountDep, page: Annotated[PageParams, Depends()]
) -> MyLiveSessionsPage:
    """Registered sessions that have not ended, soonest first."""
    return service.list_registrations(session, account.id, page)


@router.get("/me/live/recordings")
def recordings(
    session: SessionDep, account: CurrentAccountDep, page: Annotated[PageParams, Depends()]
) -> MyLiveSessionsPage:
    """Ended registered sessions that have a recording, newest first."""
    return service.list_recordings(session, account.id, page)


@router.get("/me/badges")
def badges(session: SessionDep, account: CurrentAccountDep) -> StudentBadges:
    """The number shown on the side menu's "My live sessions"."""
    return StudentBadges(live=service.count_live_badge(session, account.id))
