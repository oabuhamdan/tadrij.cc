"""System endpoints: `GET /api/health` and `GET /api/time` (both public)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import Engine

from app.core.access import public
from app.core.errors import ApiError, ApiErrorBody
from app.system import service
from app.system.schemas import HealthOut, TimeOut

router = APIRouter(tags=["system"], dependencies=[Depends(public)])


def _probe_engine(request: Request) -> Engine:
    engine: Engine = request.app.state.probe_engine
    return engine


@router.get(
    "/health",
    responses={503: {"model": ApiErrorBody, "description": "The database does not answer"}},
)
def health(probe_engine: Annotated[Engine, Depends(_probe_engine)]) -> HealthOut:
    """200 when the database answers within 2 s, otherwise 503 `service_unavailable`."""
    if not service.database_answers(probe_engine):
        raise ApiError(503, "service_unavailable", "The service is temporarily unavailable.")
    return HealthOut(status="ok")


@router.get("/time")
def time() -> TimeOut:
    """The app clock, so the frontend and operators share one "now"."""
    return service.current_time()
