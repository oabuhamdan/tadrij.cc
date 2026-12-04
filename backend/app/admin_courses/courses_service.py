"""Course approval (A04): the admin's list, approve and ask-for-changes.

Both decisions lock the course row `FOR UPDATE`, so two admins deciding the same course end
consistent: the second one finds it no longer `in_review` and gets 409.
"""

import logging
import re
from collections import defaultdict

from sqlalchemy import Select, case, func, select
from sqlalchemy.orm import Session

from app.admin_courses.schemas import (
    AdminCourseCounts,
    AdminCoursePage,
    AdminCourseRow,
    AdminCourseTopic,
    AdminCourseTrainer,
    CourseStatus,
    CourseStatusFilter,
)
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.pagination import PageParams
from app.courses.models import Course, CourseTopic, Lesson
from app.roadmaps.models import Path, Topic
from app.trainers.models import SLUG_PATTERN, Trainer

logger = logging.getLogger("tadrij.admin")

MAX_SLUG_LENGTH = 64

_lesson_count = (
    select(func.count(Lesson.id))
    .where(Lesson.course_id == Course.id)
    .correlate(Course)
    .scalar_subquery()
)
_status_rank = case({"in_review": 0, "published": 1}, value=Course.status, else_=2)


def list_courses(session: Session, status: CourseStatusFilter, page: PageParams) -> AdminCoursePage:
    """A page of courses, `in_review` first, then published by `display_order`, then draft.

    Three statements however many rows: the per-status counts, the page, and the topics.
    """
    counts = _counts(session)
    wanted = [] if status is CourseStatusFilter.all else [Course.status == status.value]
    total = counts.model_dump()[status.value] if wanted else sum(counts.model_dump().values())
    statement = (
        _row_query()
        .where(*wanted)
        .order_by(_status_rank, Course.display_order, Course.slug)
        .limit(page.limit)
        .offset(page.offset)
    )
    return AdminCoursePage(
        items=_rows(session, statement),
        total=total,
        limit=page.limit,
        offset=page.offset,
        counts=counts,
    )


def approve(session: Session, slug: str, actor_id: int) -> AdminCourseRow:
    """Publish an `in_review` course that has lessons; stamps the reviewer and clears the note."""
    course = _locked_in_review(session, slug)
    has_lessons = session.scalar(select(Lesson.id).where(Lesson.course_id == course.id).limit(1))
    if has_lessons is None:
        raise ApiError(409, "course_incomplete", "This course has no lessons yet.")
    _decide(course, "published", None, actor_id)
    session.flush()
    logger.info("admin.course_approved course=%s actor=%s", course.id, actor_id)
    return _row_of(session, course.id)


def request_changes(session: Session, slug: str, note: str, actor_id: int) -> AdminCourseRow:
    """Send an `in_review` course back to `draft` with the admin's note."""
    course = _locked_in_review(session, slug)
    _decide(course, "draft", note, actor_id)
    session.flush()
    logger.info("admin.course_changes_requested course=%s actor=%s", course.id, actor_id)
    return _row_of(session, course.id)


def _decide(course: Course, status: CourseStatus, note: str | None, actor_id: int) -> None:
    now = clock.now()
    course.status = status
    course.review_note = note
    course.reviewed_at = now
    course.reviewed_by_account_id = actor_id
    course.updated_at = now


def _locked_in_review(session: Session, slug: str) -> Course:
    well_formed = len(slug) <= MAX_SLUG_LENGTH and re.fullmatch(SLUG_PATTERN, slug) is not None
    course = (
        session.scalars(select(Course).where(Course.slug == slug).with_for_update()).first()
        if well_formed
        else None
    )
    if course is None:
        raise ApiError(404, "course_not_found", "This course does not exist.")
    if course.status != "in_review":
        raise ApiError(409, "course_not_in_review", "This course is not waiting for review.")
    return course


def _counts(session: Session) -> AdminCourseCounts:
    grouped = dict(
        session.execute(select(Course.status, func.count()).group_by(Course.status)).all()
    )
    return AdminCourseCounts(
        in_review=grouped.get("in_review", 0),
        published=grouped.get("published", 0),
        draft=grouped.get("draft", 0),
    )


def _row_query() -> Select[Course, Trainer, int]:
    return select(Course, Trainer, _lesson_count).join(Trainer, Trainer.id == Course.trainer_id)


def _row_of(session: Session, course_id: int) -> AdminCourseRow:
    return _rows(session, _row_query().where(Course.id == course_id))[0]


def _rows(session: Session, statement: Select[Course, Trainer, int]) -> list[AdminCourseRow]:
    """Rows of the statement plus their topics, found by one more statement for all of them."""
    found = session.execute(statement).all()
    topics = _topics_of(session, [course.id for course, _, _ in found])
    return [
        AdminCourseRow(
            slug=course.slug,
            title=Localized(ar=course.title_ar, en=course.title_en),
            status=_status_of(course),
            trainer=AdminCourseTrainer(
                slug=trainer.slug, name=Localized(ar=trainer.name_ar, en=trainer.name_en)
            ),
            lesson_count=lessons,
            topic=topics.get(course.id),
            review_note=course.review_note,
            updated_at=course.updated_at,
        )
        for course, trainer, lessons in found
    ]


def _status_of(course: Course) -> CourseStatus:
    if course.status == "published":
        return "published"
    return "in_review" if course.status == "in_review" else "draft"


def _topics_of(session: Session, course_ids: list[int]) -> dict[int, AdminCourseTopic]:
    """The first topic of each course (by path `display_order`) and how many others it feeds."""
    if not course_ids:
        return {}
    rows = session.execute(
        select(CourseTopic.course_id, Path, Topic)
        .join(Topic, Topic.id == CourseTopic.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(CourseTopic.course_id.in_(course_ids))
        .distinct()
        .order_by(
            CourseTopic.course_id,
            Path.display_order,
            Path.slug,
            Topic.step,
            Topic.step_position,
        )
    ).all()
    grouped: dict[int, list[tuple[Path, Topic]]] = defaultdict(list)
    for course_id, path, topic in rows:
        grouped[course_id].append((path, topic))
    return {
        course_id: AdminCourseTopic(
            path_slug=found[0][0].slug,
            path_title=Localized(ar=found[0][0].title_ar, en=found[0][0].title_en),
            topic_title=Localized(ar=found[0][1].title_ar, en=found[0][1].title_en),
            more=len(found) - 1,
        )
        for course_id, found in grouped.items()
    }
