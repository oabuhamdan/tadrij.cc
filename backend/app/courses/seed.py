"""Seed the design's six sample courses (P04, P05); idempotent."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.media import validate_user_url
from app.courses.models import Course, CourseTopic, Lesson
from app.courses.sample_courses import (
    EXTRA_TRAINERS,
    SAMPLE_COURSES,
    SAMPLE_VIDEO_URL,
    SampleCourse,
)
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

DEPENDS_ON = ("trainers", "roadmaps")


def seed(session: Session) -> None:
    """Add missing trainers, then upsert courses on `slug`, lessons on position, links to match."""
    video_url = validate_user_url(SAMPLE_VIDEO_URL, frozenset({"www.youtube-nocookie.com"}))
    _insert_missing_trainers(session)
    for order, sample in enumerate(SAMPLE_COURSES, start=1):
        course = _upsert_course(session, sample, order)
        _upsert_lessons(session, course, sample, video_url)
        _replace_topic_links(session, course, sample)


def _insert_missing_trainers(session: Session) -> None:
    """Insert a trainer only when its slug is absent; an existing one is never touched."""
    for slug, name_ar, name_en, portrait in EXTRA_TRAINERS:
        if session.scalar(select(Trainer.id).where(Trainer.slug == slug)) is None:
            session.add(
                Trainer(
                    slug=slug,
                    name_ar=name_ar,
                    name_en=name_en,
                    portrait=portrait,
                    created_at=clock.now(),
                )
            )
    session.flush()


def _upsert_course(session: Session, sample: SampleCourse, order: int) -> Course:
    now = clock.now()
    course = session.scalar(select(Course).where(Course.slug == sample.slug))
    if course is None:
        course = Course(slug=sample.slug, created_at=now)
    course.title_ar, course.title_en = sample.title_ar, sample.title_en
    course.summary_ar, course.summary_en = sample.summary_ar, sample.summary_en
    course.about_ar, course.about_en = sample.about_ar, sample.about_en
    course.trainer_id = session.scalars(
        select(Trainer.id).where(Trainer.slug == sample.trainer_slug)
    ).one()
    course.cover_kind = sample.cover_kind
    course.status = "published"
    course.display_order = order
    course.updated_at = now
    session.add(course)
    session.flush()
    return course


def _upsert_lessons(session: Session, course: Course, sample: SampleCourse, video_url: str) -> None:
    existing = {
        lesson.position: lesson
        for lesson in session.scalars(select(Lesson).where(Lesson.course_id == course.id))
    }
    for position, item in enumerate(sample.lessons, start=1):
        lesson = existing.pop(position, None) or Lesson(course_id=course.id, position=position)
        lesson.title_ar, lesson.title_en = item.title_ar, item.title_en
        lesson.duration_seconds = item.seconds
        lesson.video_url = video_url
        session.add(lesson)
    for stale in existing.values():
        session.delete(stale)
    session.flush()


def _replace_topic_links(session: Session, course: Course, sample: SampleCourse) -> None:
    path_slug, topic_slug = sample.topic
    topic_id = session.scalars(
        select(Topic.id)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == path_slug, Topic.slug == topic_slug)
    ).one()
    session.execute(delete(CourseTopic).where(CourseTopic.course_id == course.id))
    session.add_all(
        CourseTopic(course_id=course.id, topic_id=topic_id, level=level) for level in sample.levels
    )
