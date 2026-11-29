"""HTTP surface of the owner live-sessions API (O05); every route is guarded by the path policy."""

from typing import Annotated, Any

from fastapi import APIRouter, Query, Response

from app.core import clock
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import MAX_OFFSET, Page
from app.owner_live import service
from app.owner_live.schemas import (
    OwnerLiveChangeBody,
    OwnerLiveOptions,
    OwnerLiveRecordingBody,
    OwnerLiveScheduleBody,
    OwnerLiveSession,
)
from app.path_editor.policy import EditablePathDep

router = APIRouter(prefix="/owner/paths/{slug}/live", tags=["owner-live"])

MAX_LIST_LIMIT = 50
_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"model": ApiErrorBody, "description": "forbidden"},
    404: {"model": ApiErrorBody, "description": "path_not_found (admin) or session_not_found"},
}
_INVALID: dict[int | str, dict[str, Any]] = {
    409: {
        "model": ApiErrorBody,
        "description": "session_ended, session_not_ended, path_has_no_owner",
    },
    422: {"model": ApiErrorBody, "description": "validation_error and the schedule codes"},
}


@router.get("/options", responses=_DENIED)
def get_options(session: SessionDep, path: EditablePathDep) -> OwnerLiveOptions:
    """Topics of the path with their written levels, for the schedule form."""
    return service.topic_options(session, path.id)


@router.get("/sessions", responses=_DENIED)
def list_sessions(
    session: SessionDep,
    path: EditablePathDep,
    limit: Annotated[int, Query(ge=1, le=MAX_LIST_LIMIT)] = MAX_LIST_LIMIT,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> Page[OwnerLiveSession]:
    """The path's sessions: not ended first (soonest first), then ended (newest first)."""
    return service.list_sessions(session, path.id, limit, offset, clock.now())


@router.post("/sessions", status_code=201, responses={**_DENIED, **_INVALID})
def schedule_session(
    session: SessionDep, path: EditablePathDep, body: OwnerLiveScheduleBody
) -> OwnerLiveSession:
    """Schedule a session taught by the path's owner profile."""
    return service.schedule(session, path.id, body, clock.now())


@router.patch("/sessions/{session_slug}", responses={**_DENIED, **_INVALID})
def update_session(
    session: SessionDep, path: EditablePathDep, session_slug: str, body: OwnerLiveChangeBody
) -> OwnerLiveSession:
    """Change the fields sent of a session that has not ended."""
    return service.update(session, path.id, session_slug, body, clock.now())


@router.delete("/sessions/{session_slug}", status_code=204, responses={**_DENIED, **_INVALID})
def cancel_session(session: SessionDep, path: EditablePathDep, session_slug: str) -> Response:
    """Delete a session that has not ended, with its registrations."""
    service.cancel(session, path.id, session_slug, clock.now())
    return Response(status_code=204)


@router.put("/sessions/{session_slug}/recording", responses={**_DENIED, **_INVALID})
def set_recording(
    session: SessionDep, path: EditablePathDep, session_slug: str, body: OwnerLiveRecordingBody
) -> OwnerLiveSession:
    """Add or replace the recording link of an ended session."""
    return service.set_recording(session, path.id, session_slug, body.recording_url, clock.now())


@router.delete("/sessions/{session_slug}/recording", responses=_DENIED)
def clear_recording(
    session: SessionDep, path: EditablePathDep, session_slug: str
) -> OwnerLiveSession:
    """Remove the recording link of a session (any time; nothing to remove is fine)."""
    return service.clear_recording(session, path.id, session_slug, clock.now())
