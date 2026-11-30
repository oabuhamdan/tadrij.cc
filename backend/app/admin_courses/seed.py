"""Seed two `in_review` courses (design A04) for the admin to decide; idempotent.

They are not public until approved, so the public course list, trainer course counts and the
landing page do not change. Nothing is seeded in production.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.media import validate_user_url
from app.core.settings import get_settings
from app.courses.models import Course, CourseTopic, Lesson
from app.courses.sample_courses import ALL_LEVELS, SAMPLE_VIDEO_URL
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

DEPENDS_ON = ("trainers", "roadmaps", "courses")
LESSON_SECONDS = 600
FIRST_REVIEW_ORDER = 100  # after the published sample courses


@dataclass(frozen=True)
class WaitingCourse:
    """A course that waits for approval: bilingual texts, trainer, topic and lesson titles."""

    slug: str
    title: tuple[str, str]
    summary: tuple[str, str]
    about: tuple[str, str]
    trainer_slug: str
    cover_url: str | None
    topic: tuple[str, str]  # (path slug, topic slug)
    lessons: int


# design note: A04 "دورات تنتظر الموافقة" lists these two with 8 and 5 lessons
WAITING_COURSES = (
    WaitingCourse(
        "power-bi-step-by-step",
        ("Power BI خطوة بخطوة", "Power BI step by step"),
        ("من البيانات إلى لوحة تحكم كاملة.", "From raw data to a complete dashboard."),
        (
            "نبني معاً لوحة تحكم في Power BI: نستورد البيانات وننظّفها ونصمّم التقارير.",
            "Build a Power BI dashboard together: import and clean data, then design reports.",
        ),
        "sara-mansour",
        "seed/power-bi-step-by-step/640/360",
        ("data-analysis", "power-bi"),
        8,
    ),
    WaitingCourse(
        "publishing-online-for-beginners",
        ("النشر على الإنترنت للمبتدئين", "Publishing online for beginners"),
        ("انشر أول موقع لك خطوة بخطوة.", "Put your first site online, step by step."),
        (
            "نتعلّم كيف ننشر موقعاً بسيطاً على الإنترنت ونربطه باسم نطاق.",
            "Learn how to publish a simple site online and connect it to a domain name.",
        ),
        "yousef-ali",
        "seed/publishing-online-for-beginners/640/360",
        ("web-development", "deployment"),
        5,
    ),
)


def seed(session: Session) -> None:
    """Add the waiting courses that are missing; an existing one is left as an admin set it."""
    if get_settings().is_production:
        return
    video_url = validate_user_url(SAMPLE_VIDEO_URL, frozenset({"www.youtube-nocookie.com"}))
    for order, sample in enumerate(WAITING_COURSES, start=FIRST_REVIEW_ORDER):
        exists = session.scalar(select(Course.id).where(Course.slug == sample.slug))
        if exists is None:
            _insert(session, sample, order, video_url)


def _insert(session: Session, sample: WaitingCourse, order: int, video_url: str) -> None:
    now = clock.now()
    course = Course(
        slug=sample.slug,
        title_ar=sample.title[0],
        title_en=sample.title[1],
        summary_ar=sample.summary[0],
        summary_en=sample.summary[1],
        about_ar=sample.about[0],
        about_en=sample.about[1],
        trainer_id=session.scalars(
            select(Trainer.id).where(Trainer.slug == sample.trainer_slug)
        ).one(),
        cover_url=sample.cover_url,
        status="in_review",
        display_order=order,
        created_at=now,
        updated_at=now,
    )
    session.add(course)
    session.flush()
    session.add_all(
        Lesson(
            course_id=course.id,
            position=position,
            title_ar=f"الدرس {position}",
            title_en=f"Lesson {position}",
            duration_seconds=LESSON_SECONDS,
            video_url=video_url,
        )
        for position in range(1, sample.lessons + 1)
    )
    path_slug, topic_slug = sample.topic
    topic_id = session.scalars(
        select(Topic.id)
        .join(Path, Path.id == Topic.path_id)
        .where(Path.slug == path_slug, Topic.slug == topic_slug)
    ).one()
    session.add_all(
        CourseTopic(course_id=course.id, topic_id=topic_id, level=level) for level in ALL_LEVELS
    )
