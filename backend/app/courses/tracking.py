"""Tracking rules: a student follows a course and marks lessons finished (spec feature 3).

The account id always comes from the session. `completed_at` is stored at the moment the last
lesson is finished and cleared when a lesson is undone, so item 12 reads it without deriving.
"""

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ApiError
from app.courses.models import Course, CourseEnrollment, Lesson, LessonCompletion
from app.courses.schemas import CourseProgress
from app.courses.service import published_course


def get_progress(session: Session, account_id: int, slug: str) -> CourseProgress:
    """The account's progress in a published course; not tracking is an empty, valid answer."""
    course = published_course(session, slug)
    return _progress(session, account_id, course)


def track_course(session: Session, account_id: int, slug: str) -> CourseProgress:
    """Start tracking; a second call keeps the first `tracked_at`."""
    course = published_course(session, slug)
    session.execute(
        insert(CourseEnrollment)
        .values(account_id=account_id, course_id=course.id, tracked_at=clock.now())
        .on_conflict_do_nothing()
    )
    return _progress(session, account_id, course)


def set_lesson_finished(
    session: Session, account_id: int, slug: str, position: int, finished: bool
) -> CourseProgress:
    """Mark a lesson finished or undo it (both idempotent); only for a tracked course.

    Finishing the last unfinished lesson sets `completed_at`; undoing any lesson clears it.
    """
    course = published_course(session, slug)
    lesson_id = session.scalars(
        select(Lesson.id).where(Lesson.course_id == course.id, Lesson.position == position)
    ).one_or_none()
    if lesson_id is None:
        raise ApiError(404, "lesson_not_found", "This lesson does not exist.")
    enrollment = session.scalars(
        select(CourseEnrollment)
        .where(CourseEnrollment.account_id == account_id, CourseEnrollment.course_id == course.id)
        .with_for_update()
    ).one_or_none()
    if enrollment is None:
        raise ApiError(409, "not_tracking", "Track this course first.")
    if finished:
        session.execute(
            insert(LessonCompletion)
            .values(account_id=account_id, lesson_id=lesson_id, finished_at=clock.now())
            .on_conflict_do_nothing()
        )
    else:
        session.execute(
            delete(LessonCompletion).where(
                LessonCompletion.account_id == account_id, LessonCompletion.lesson_id == lesson_id
            )
        )
    progress = _progress(session, account_id, course, enrollment)
    all_done = progress.finished_count == progress.lesson_count
    if all_done and enrollment.completed_at is None:
        enrollment.completed_at = clock.now()
    elif not all_done:
        enrollment.completed_at = None
    session.flush()
    return progress.model_copy(update={"completed_at": enrollment.completed_at})


def _progress(
    session: Session,
    account_id: int,
    course: Course,
    enrollment: CourseEnrollment | None = None,
) -> CourseProgress:
    """Progress from two queries (lessons, finished) plus the enrollment when not given."""
    lesson_count = session.scalar(
        select(func.count()).select_from(Lesson).where(Lesson.course_id == course.id)
    )
    if enrollment is None:
        enrollment = session.get(CourseEnrollment, (account_id, course.id))
    if enrollment is None:
        return CourseProgress(
            tracking=False,
            finished_positions=[],
            finished_count=0,
            lesson_count=lesson_count or 0,
            next_position=None,
            completed_at=None,
        )
    finished = list(
        session.scalars(
            select(Lesson.position)
            .join(LessonCompletion, LessonCompletion.lesson_id == Lesson.id)
            .where(LessonCompletion.account_id == account_id, Lesson.course_id == course.id)
            .order_by(Lesson.position)
        )
    )
    total = lesson_count or 0
    done = set(finished)
    next_position = next((n for n in range(1, total + 1) if n not in done), None)
    return CourseProgress(
        tracking=True,
        finished_positions=finished,
        finished_count=len(finished),
        lesson_count=total,
        next_position=next_position,
        completed_at=enrollment.completed_at,
    )
