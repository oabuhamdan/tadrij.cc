"""Catalogue rules: which courses the public sees, how a path filters them, what a card shows."""

import logging
from typing import cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.media import InvalidMediaError, cover_url_or_none, embed_url_allowed, media_url
from app.core.pagination import Page, PageParams
from app.courses.models import LEVELS, Course, CourseTopic, Lesson
from app.courses.schemas import (
    CourseCard,
    CourseDetail,
    CoursePath,
    CoursePathRef,
    DetailTrainer,
    LessonItem,
    Level,
    Part,
)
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


def get_course_detail(session: Session, slug: str) -> CourseDetail:
    """The public page of a published course; an unknown or unpublished slug is the same 404.

    Loads the course, trainer, owned path, lessons and parts in a fixed number of queries.
    """
    course = published_course(session, slug)
    trainers = _trainers(session, [course.trainer_id])
    lessons = session.scalars(
        select(Lesson).where(Lesson.course_id == course.id).order_by(Lesson.position)
    ).all()
    parts = _parts(session, course.id)
    card = _card(
        course,
        trainers[course.trainer_id],
        (len(lessons), sum(lesson.duration_seconds for lesson in lessons)),
        parts[0].path if parts else None,
    )
    owned = _owned_path(session, course.trainer_id)
    return CourseDetail(
        **card.model_dump(exclude={"trainer"}),
        about=Localized(ar=course.about_ar, en=course.about_en),
        trainer=DetailTrainer(**card.trainer.model_dump(), owns_path=owned),
        parts=parts,
        lessons=[_lesson_item(course.slug, lesson) for lesson in lessons],
    )


def published_course(session: Session, slug: str) -> Course:
    """The published course with this slug; an unknown or unpublished one is 404."""
    course = session.scalars(
        select(Course).where(Course.slug == slug, Course.status == PUBLISHED)
    ).one_or_none()
    if course is None:
        raise ApiError(404, "course_not_found", "This course does not exist.")
    return course


def _owned_path(session: Session, trainer_id: int) -> CoursePathRef | None:
    """The first live path the trainer owns."""
    row = session.execute(
        select(Path.slug, Path.title_ar, Path.title_en)
        .where(Path.owner_id == trainer_id, Path.status == "live")
        .order_by(Path.display_order, Path.slug)
        .limit(1)
    ).first()
    return (
        None if row is None else CoursePathRef(slug=row[0], title=Localized(ar=row[1], en=row[2]))
    )


def _parts(session: Session, course_id: int) -> list[Part]:
    """The topics the course feeds, by path order then step, with levels in depth order."""
    rows = session.execute(
        select(
            Path.slug,
            Path.title_ar,
            Path.title_en,
            Topic.slug,
            Topic.title_ar,
            Topic.title_en,
            CourseTopic.level,
        )
        .join(Topic, Topic.id == CourseTopic.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(CourseTopic.course_id == course_id, Path.status.in_(SHOWN_PATH_STATUSES))
        .order_by(Path.display_order, Path.slug, Topic.step, Topic.step_position)
    ).all()
    parts: dict[tuple[str, str], Part] = {}
    for path_slug, path_ar, path_en, topic_slug, topic_ar, topic_en, level in rows:
        key = (path_slug, topic_slug)
        if key not in parts:
            parts[key] = Part(
                path=CoursePathRef(slug=path_slug, title=Localized(ar=path_ar, en=path_en)),
                topic=CoursePathRef(slug=topic_slug, title=Localized(ar=topic_ar, en=topic_en)),
                levels=[],
            )
        parts[key].levels.append(cast(Level, level))
    for part in parts.values():
        part.levels.sort(key=LEVELS.index)
    return list(parts.values())


def _lesson_item(course_slug: str, lesson: Lesson) -> LessonItem:
    """A lesson; a stored video link that may not be embedded is dropped and logged."""
    video_url = lesson.video_url
    if video_url is not None and not embed_url_allowed(video_url):
        logger.warning("course %s lesson %s video is not embeddable", course_slug, lesson.position)
        video_url = None
    return LessonItem(
        position=lesson.position,
        title=Localized(ar=lesson.title_ar, en=lesson.title_en),
        duration_seconds=lesson.duration_seconds,
        video_url=video_url,
    )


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


def _primary_paths(session: Session, course_ids: list[int]) -> dict[int, CoursePathRef]:
    """The first path each course feeds: by path order, then the topic's place on the route."""
    rows = session.execute(
        select(CourseTopic.course_id, Path.slug, Path.title_ar, Path.title_en)
        .join(Topic, Topic.id == CourseTopic.topic_id)
        .join(Path, Path.id == Topic.path_id)
        .where(CourseTopic.course_id.in_(course_ids), Path.status.in_(SHOWN_PATH_STATUSES))
        .order_by(Path.display_order, Path.slug, Topic.step, Topic.step_position)
    ).all()
    found: dict[int, CoursePathRef] = {}
    for course_id, slug, ar, en in rows:
        found.setdefault(course_id, CoursePathRef(slug=slug, title=Localized(ar=ar, en=en)))
    return found


def _card(
    course: Course, trainer: Owner, size: tuple[int, int], path: CoursePathRef | None
) -> CourseCard:
    lesson_count, seconds = size
    return CourseCard(
        slug=course.slug,
        title=Localized(ar=course.title_ar, en=course.title_en),
        summary=Localized(ar=course.summary_ar, en=course.summary_en),
        cover_url=cover_url_or_none(course.cover_url, f"course {course.slug}"),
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
