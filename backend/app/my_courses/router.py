"""`GET /api/me/courses`: the signed-in student's tracked courses (HTTP only)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.policies import CurrentAccountDep
from app.core.db import SessionDep
from app.core.pagination import PageParams
from app.my_courses import service
from app.my_courses.schemas import MyCoursesPage

router = APIRouter(tags=["my-courses"])


@router.get("/me/courses")
def my_courses(
    session: SessionDep,
    account: CurrentAccountDep,
    page: Annotated[PageParams, Depends()],
    status: service.Status = "in_progress",
) -> MyCoursesPage:
    """One tab (`in_progress` or `completed`) of the account's courses and both counts."""
    return service.list_my_courses(session, account.id, status, page)
