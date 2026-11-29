"""HTTP of the owner overview: the O01 screen, owners and admins only."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query

from app.core import clock
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import PageParams
from app.owner_overview import overview_service, students_service
from app.owner_overview.schemas import OwnerOverview, OwnerOverviewDays
from app.owner_overview.students_schemas import OwnerStudentDetail, OwnerStudentPage, StudentGroup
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


MAX_QUERY_LENGTH = 80
MAX_STUDENT_ID = 2**63 - 1


@router.get("/owner/paths/{slug}/students", responses=NOT_ALLOWED)
def list_students(
    session: SessionDep,
    path: EditablePathDep,
    params: Annotated[PageParams, Depends()],
    group: Annotated[StudentGroup, Query(description="risk, active, new or all")] = "all",
    q: Annotated[str, Query(max_length=MAX_QUERY_LENGTH, description="Name search")] = "",
) -> OwnerStudentPage:
    """The path's students (names and progress only), oldest last activity first."""
    return students_service.list_students(
        session, path.id, params, group, q, clock.now(), clock.zone()
    )


@router.get("/owner/paths/{slug}/students/{student_id}", responses=NOT_ALLOWED)
def get_student(
    session: SessionDep,
    path: EditablePathDep,
    student_id: Annotated[int, Path(ge=1, le=MAX_STUDENT_ID)],
) -> OwnerStudentDetail:
    """One student's route position, weekly activity and hint; 404 `student_not_found`."""
    return students_service.get_student(session, path.id, student_id, clock.now(), clock.zone())
