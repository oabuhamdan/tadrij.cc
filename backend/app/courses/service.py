"""Catalogue rules: which courses the public sees, how a path filters them, what a card shows."""

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.i18n import Localized
from app.core.media import InvalidMediaError, media_url
from app.core.pagination import Page, PageParams
from app.courses.models import Course, CourseTopic, Lesson
from app.courses.schemas import CourseCard, CoursePath, PathRef
from app.roadmaps.models import Path, Topic
from app.roadmaps.schemas import Owner
from app.trainers.models import Trainer

logger = logging.getLogger(__name__)

PUBLISHED = "published"
SHOWN_PATH_STATUSES = ("live", "coming_soon")


def list_course_cards(
    session: Session, page: PageParams, path_slug: str | None
) -> Page[CourseCard]:
    """One page of published courses by `display_order`, then slug.

    `path_slug` keeps only the courses that feed a topic of that path.

    Counts, durations, trainers and primary paths load in one query each for the whole page.
    """
    visible = Course.status == PUBLISHED
    if path_slug is not None:
        feeds_path = (
            select(CourseTopic.course_id)
            .join(Topic, Topic.id == CourseTopic.topic_id)
            .join(Path, Path.id == Topic.path_id)
            .where(Path.slug == path_slug)
        )
        visible = visible & Course.id.in_(feeds_path)
    total = session.scalar(select(func.count()).select_from(Course).where(visible)) or 0
    courses = session.scalars(
        select(Course)
        .where(visible)
        .order_by(Course.display_order, Course.slug)
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    ids = [course.id for course in courses]
    trainers = _trainers(session, [course.trainer_id for course in courses])
    sizes = _sizes(session, ids)
    paths = _primary_paths(session, ids)
    items = [
        _card(
            course, trainers[course.trainer_id], sizes.get(course.id, (0, 0)), paths.get(course.id)
        )
        for course in courses
    ]
    return Page[CourseCard](items=items, total=total, limit=page.limit, offset=page.offset)


def list_course_paths(session: Session) -> list[CoursePath]:
    """Live paths with at least one published course, in path order, with their course counts."""
    rows = session.execute(
        select(Path.slug, Path.title_ar, Path.title_en, func.count(func.distinct(Course.id)))
        .join(Topic, Topic.path_id == Path.id)
        .join(CourseTopic, CourseTopic.topic_id == Topic.id)
        .join(Course, Course.id == CourseTopic.course_id)
        .where(Path.status == "live", Course.status == PUBLISHED)
        .group_by(Path.id)
        .order_by(Path.display_order, Path.slug)
    ).all()
    return [
        CoursePath(slug=slug, title=Localized(ar=ar, en=en), course_count=count)
        for slug, ar, en, count in rows
    ]


def _trainers(session: Session, trainer_ids: list[int]) -> dict[int, Owner]:
    rows = session.scalars(select(Trainer).where(Trainer.id.in_(trainer_ids))).all()
    return {trainer.id: _owner(trainer) for trainer in rows}


def _sizes(session: Session, course_ids: list[int]) -> dict[int, tuple[int, int]]:
    """Lesson count and total seconds per course."""
    rows = session.execute(
        select(Lesson.course_id, func.count(), func.sum(Lesson.duration_seconds))
        .where(Lesson.course_id.in_(course_ids))
        .group_by(Lesson.course_id)
    ).all()
    return {course_id: (count, int(seconds)) for course_id, count, seconds in rows}


def _primary_paths(session: Session, course_ids: list[int]) -> dict[int, PathRef]:
    """The first path each course feeds: by path order, then the topic's place on the route."""
    rows = session.execute(
        select(CourseTopic.course_id, Path.slug, Path.title_ar, Path.title_en)
        .join(Topic, Topic.id == CourseTopic.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(CourseTopic.course_id.in_(course_ids), Path.status.in_(SHOWN_PATH_STATUSES))
        .order_by(Path.display_order, Path.slug, Topic.step, Topic.step_position)
    ).all()
    found: dict[int, PathRef] = {}
    for course_id, slug, ar, en in rows:
        found.setdefault(course_id, PathRef(slug=slug, title=Localized(ar=ar, en=en)))
    return found


def _card(
    course: Course, trainer: Owner, size: tuple[int, int], path: PathRef | None
) -> CourseCard:
    lesson_count, seconds = size
    return CourseCard(
        slug=course.slug,
        title=Localized(ar=course.title_ar, en=course.title_en),
        summary=Localized(ar=course.summary_ar, en=course.summary_en),
        cover_kind=course.cover_kind,
        lesson_count=lesson_count,
        duration_minutes=(seconds + 30) // 60,
        trainer=trainer,
        path=path,
    )


def _owner(trainer: Trainer) -> Owner:
    return Owner(
        slug=trainer.slug,
        name=Localized(ar=trainer.name_ar, en=trainer.name_en),
        portrait=trainer.portrait,
        photo_url=_photo_url(trainer),
    )


def _photo_url(trainer: Trainer) -> str | None:
    """The photo as a full URL; a stored value that is not valid is dropped and logged by slug."""
    if trainer.photo is None:
        return None
    try:
        return media_url(trainer.photo)
    except InvalidMediaError:
        logger.warning("trainer %s photo is not a valid media value", trainer.slug)
        return None
