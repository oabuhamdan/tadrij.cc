"""Course endpoints: public catalogue and course page (P04, P05), signed-in tracking."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.auth.policies import CurrentAccountDep
from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.courses import service, tracking
from app.courses.schemas import CourseCard, CourseDetail, CoursePath, CourseProgress
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["courses"])

PathSlugQuery = Annotated[str | None, Query(min_length=1, max_length=64, pattern=SLUG_PATTERN)]


@router.get("/courses", dependencies=[Depends(public)])
def list_courses(
    session: SessionDep, page: Annotated[PageParams, Depends()], path: PathSlugQuery = None
) -> Page[CourseCard]:
    """Published courses in catalogue order, optionally only those feeding one path."""
    return service.list_course_cards(session, page, path)


@router.get("/courses/paths", dependencies=[Depends(public)])
def list_course_paths(session: SessionDep) -> list[CoursePath]:
    """The paths that have published courses, for the filter pills."""
    return service.list_course_paths(session)


CourseSlugPath = Annotated[str, Path(min_length=1, max_length=64, pattern=SLUG_PATTERN)]


@router.get("/courses/{slug}", dependencies=[Depends(public)])
def get_course(session: SessionDep, slug: CourseSlugPath) -> CourseDetail:
    """One published course with its lessons and the topics it feeds; 404 for any other."""
    return service.get_course_detail(session, slug)


PositionPath = Annotated[int, Path(ge=1, le=500)]


@router.get("/courses/{slug}/tracking")
def get_tracking(
    session: SessionDep, account: CurrentAccountDep, slug: CourseSlugPath
) -> CourseProgress:
    """The signed-in student's progress in a course (not tracking is `tracking: false`)."""
    return tracking.get_progress(session, account.id, slug)


@router.put("/courses/{slug}/tracking")
def track_course(
    session: SessionDep, account: CurrentAccountDep, slug: CourseSlugPath
) -> CourseProgress:
    """Start tracking a course; repeating it changes nothing."""
    return tracking.track_course(session, account.id, slug)


@router.put("/courses/{slug}/lessons/{position}/finished")
def finish_lesson(
    session: SessionDep, account: CurrentAccountDep, slug: CourseSlugPath, position: PositionPath
) -> CourseProgress:
    """Mark a lesson finished (409 `not_tracking` unless the course is tracked)."""
    return tracking.set_lesson_finished(session, account.id, slug, position, finished=True)


@router.delete("/courses/{slug}/lessons/{position}/finished")
def unfinish_lesson(
    session: SessionDep, account: CurrentAccountDep, slug: CourseSlugPath, position: PositionPath
) -> CourseProgress:
    """Undo a finished lesson; clears the course's completion."""
    return tracking.set_lesson_finished(session, account.id, slug, position, finished=False)
