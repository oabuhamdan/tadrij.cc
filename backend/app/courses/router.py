"""Course catalogue endpoints (P04): public, read only."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.courses import service
from app.courses.schemas import CourseCard, CourseDetail, CoursePath
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["courses"], dependencies=[Depends(public)])

PathSlugQuery = Annotated[str | None, Query(min_length=1, max_length=64, pattern=SLUG_PATTERN)]


@router.get("/courses")
def list_courses(
    session: SessionDep, page: Annotated[PageParams, Depends()], path: PathSlugQuery = None
) -> Page[CourseCard]:
    """Published courses in catalogue order, optionally only those feeding one path."""
    return service.list_course_cards(session, page, path)


@router.get("/courses/paths")
def list_course_paths(session: SessionDep) -> list[CoursePath]:
    """The paths that have published courses, for the filter pills."""
    return service.list_course_paths(session)


CourseSlugPath = Annotated[str, Path(min_length=1, max_length=64, pattern=SLUG_PATTERN)]


@router.get("/courses/{slug}")
def get_course(session: SessionDep, slug: CourseSlugPath) -> CourseDetail:
    """One published course with its lessons and the topics it feeds; 404 for any other."""
    return service.get_course_detail(session, slug)
