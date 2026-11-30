"""Admin routes for course approval and the live schedule; every route is admin-only."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query

from app.admin_courses import courses_service, live_service
from app.admin_courses.schemas import (
    AdminCourseChangesForm,
    AdminCoursePage,
    AdminCourseRow,
    AdminLiveRow,
    CourseStatusFilter,
    LiveWhen,
)
from app.auth.policies import CurrentAccount, require_admin
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import Page, PageParams
from app.core.rate_limit import rate_limit

router = APIRouter(tags=["admin-courses"])

CourseSlug = Annotated[str, Path(max_length=256)]  # a malformed slug is 404, checked in the service
admin_write = [Depends(require_admin), Depends(rate_limit("admin-write"))]
DECISION: dict[int | str, dict[str, Any]] = {
    404: {"model": ApiErrorBody, "description": "course_not_found"},
    409: {"model": ApiErrorBody, "description": "course_not_in_review or course_incomplete"},
}


@router.get("/admin/courses", dependencies=[Depends(require_admin)])
def list_courses(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    status: Annotated[CourseStatusFilter, Query()] = CourseStatusFilter.all,
) -> AdminCoursePage:
    """Courses waiting for a decision first, then published, then draft, with status counts."""
    return courses_service.list_courses(session, status, page)


@router.post("/admin/courses/{slug}/approve", dependencies=admin_write, responses=DECISION)
def approve_course(
    slug: CourseSlug,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminCourseRow:
    """Publish a course that waits for review."""
    return courses_service.approve(session, slug, actor.id)


@router.post("/admin/courses/{slug}/request-changes", dependencies=admin_write, responses=DECISION)
def request_course_changes(
    slug: CourseSlug,
    form: AdminCourseChangesForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminCourseRow:
    """Send a course that waits for review back to draft with a note for its trainer."""
    return courses_service.request_changes(session, slug, form.note, actor.id)


@router.get("/admin/live", dependencies=[Depends(require_admin)])
def list_live(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    when: Annotated[LiveWhen, Query()] = LiveWhen.all,
) -> Page[AdminLiveRow]:
    """Live sessions: upcoming soonest first, then ended newest first; no join or recording link."""
    return live_service.list_live(session, when, page)
