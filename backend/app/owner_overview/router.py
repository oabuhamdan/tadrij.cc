"""HTTP of the owner overview: the O01 screen, owners and admins only."""

from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.core import clock
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.owner_overview import overview_service
from app.owner_overview.schemas import OwnerOverview, OwnerOverviewDays
from app.path_editor.policy import EditablePathDep

router = APIRouter(tags=["owner-overview"])

NOT_ALLOWED: dict[int | str, dict[str, Any]] = {
    403: {"model": ApiErrorBody, "description": "forbidden"},
    404: {"model": ApiErrorBody, "description": "path_not_found (admin only)"},
}


@router.get("/owner/paths/{slug}/overview", responses=NOT_ALLOWED)
def get_overview(
    session: SessionDep,
    path: EditablePathDep,
    days: Annotated[
        OwnerOverviewDays, Query(description="Period: 7, 30 or 90 days")
    ] = OwnerOverviewDays.month,
) -> OwnerOverview:
    """What needs the owner, the KPIs, path health, stalled students and the next session."""
    return overview_service.get_overview(session, path.id, int(days), clock.now(), clock.zone())
