"""The student's tracked courses: tabs, progress, ordering (design S04, spec feature `my-courses`).

Three queries however many courses: tab counts, the page (progress joined in), next lessons.
"""

from typing import Any, Literal

from sqlalchemy import Row, Select, func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.core.i18n import Localized
from app.core.media import cover_url_or_none
from app.core.pagination import PageParams
from app.courses.models import Course, CourseEnrollment, Lesson, LessonCompletion
from app.my_courses.schemas import CourseTrainer, MyCourse, MyCoursesPage, NextLesson, TabCounts
from app.trainers.models import Trainer

Status = Literal["in_progress", "completed"]
SECONDS_PER_MINUTE = 60


def list_my_courses(
    session: Session, account_id: int, status: Status, page: PageParams
) -> MyCoursesPage:
    """One tab of the account's published tracked courses, with both tab counts."""
    counts = _counts(session, account_id)
    rows = session.execute(_page_query(account_id, status).limit(page.limit).offset(page.offset))
    found = rows.all()
    next_lessons = _next_lessons(session, account_id, [row.course_id for row in found])
    items = [_course(row, next_lessons.get(row.course_id)) for row in found]
    total = counts.completed if status == "completed" else counts.in_progress
    return MyCoursesPage(
        items=items, total=total, limit=page.limit, offset=page.offset, counts=counts
    )


def _tracked(account_id: int) -> Select[Any]:
    """Enrollments of the account on published courses (the base of every query)."""
    return (
        select(CourseEnrollment.course_id)
        .join(Course, Course.id == CourseEnrollment.course_id)
        .where(CourseEnrollment.account_id == account_id, Course.status == "published")
    )


def _counts(session: Session, account_id: int) -> TabCounts:
    """Both tab numbers in one query."""
    done = CourseEnrollment.completed_at.is_not(None)
    row = session.execute(
        _tracked(account_id).with_only_columns(
            func.count().filter(done), func.count().filter(~done)
        )
    ).one()
    return TabCounts(in_progress=row[1], completed=row[0])


def _page_query(account_id: int, status: Status) -> Select[Any]:
    """Courses of the tab with trainer, lesson count, finished count and ordering."""
    lessons = (
        select(Lesson.course_id, func.count().label("lesson_count"))
        .group_by(Lesson.course_id)
        .subquery()
    )
    finished = (
        select(
            Lesson.course_id,
            func.count().label("finished_count"),
            func.max(LessonCompletion.finished_at).label("last_finished_at"),
        )
        .join(LessonCompletion, LessonCompletion.lesson_id == Lesson.id)
        .where(LessonCompletion.account_id == account_id)
        .group_by(Lesson.course_id)
        .subquery()
    )
    activity = func.greatest(
        CourseEnrollment.tracked_at,
        func.coalesce(finished.c.last_finished_at, CourseEnrollment.tracked_at),
    )
    query = (
        select(Course.id.label("course_id"), Course.slug, Course.title_ar, Course.title_en)
        .add_columns(
            Course.cover_url,
            Trainer.slug.label("trainer_slug"),
            Trainer.name_ar.label("trainer_name_ar"),
            Trainer.name_en.label("trainer_name_en"),
            func.coalesce(lessons.c.lesson_count, 0).label("lesson_count"),
            func.coalesce(finished.c.finished_count, 0).label("finished_count"),
            CourseEnrollment.tracked_at,
            CourseEnrollment.completed_at,
        )
        .select_from(CourseEnrollment)
        .join(Course, Course.id == CourseEnrollment.course_id)
        .join(Trainer, Trainer.id == Course.trainer_id)
        .outerjoin(lessons, lessons.c.course_id == Course.id)
        .outerjoin(finished, finished.c.course_id == Course.id)
        .where(CourseEnrollment.account_id == account_id, Course.status == "published")
    )
    if status == "completed":
        return query.where(CourseEnrollment.completed_at.is_not(None)).order_by(
            CourseEnrollment.completed_at.desc(), Course.slug
        )
    return query.where(CourseEnrollment.completed_at.is_(None)).order_by(
        activity.desc(), Course.slug
    )


def _next_lessons(session: Session, account_id: int, course_ids: list[int]) -> dict[int, Lesson]:
    """The first unfinished lesson of each given course, by one query."""
    if not course_ids:
        return {}
    unfinished = (
        select(Lesson)
        .ext(distinct_on(Lesson.course_id))
        .outerjoin(
            LessonCompletion,
            (LessonCompletion.lesson_id == Lesson.id) & (LessonCompletion.account_id == account_id),
        )
        .where(Lesson.course_id.in_(course_ids), LessonCompletion.lesson_id.is_(None))
        .order_by(Lesson.course_id, Lesson.position)
    )
    return {lesson.course_id: lesson for lesson in session.scalars(unfinished)}


def _course(r: Row[Any], lesson: Lesson | None) -> MyCourse:
    """Build one row; percent is the floor of the share finished, 100 once completed."""
    percent = 100 if r.completed_at is not None else _percent(r.finished_count, r.lesson_count)
    next_lesson = None
    if lesson is not None:
        minutes = max(1, (lesson.duration_seconds + SECONDS_PER_MINUTE // 2) // SECONDS_PER_MINUTE)
        next_lesson = NextLesson(
            position=lesson.position,
            title=Localized(ar=lesson.title_ar, en=lesson.title_en),
            minutes=minutes,
        )
    return MyCourse(
        slug=r.slug,
        title=Localized(ar=r.title_ar, en=r.title_en),
        cover_url=cover_url_or_none(r.cover_url, f"course {r.slug}"),
        trainer=CourseTrainer(
            slug=r.trainer_slug, name=Localized(ar=r.trainer_name_ar, en=r.trainer_name_en)
        ),
        lesson_count=r.lesson_count,
        finished_count=r.finished_count,
        percent=percent,
        next_lesson=next_lesson,
        tracked_at=r.tracked_at,
        completed_at=r.completed_at,
    )


def _percent(finished: int, total: int) -> int:
    """Floor of 100 * finished / total; 0 for a course without lessons."""
    return 100 * finished // total if total else 0
