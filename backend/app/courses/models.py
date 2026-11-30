"""Tables of the courses feature: courses, lessons, topic links, tracking and finished lessons."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    PrimaryKeyConstraint,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.roadmaps.models import COVER_KINDS
from app.trainers.models import SLUG_PATTERN

COURSE_STATUSES = ("draft", "in_review", "published")
LEVELS = ("essentials", "practitioner", "mastery")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Course(Base):
    """A trainer's course; only `published` ones are public (approval is item 20)."""

    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_format"),
        CheckConstraint("length(trim(title_ar)) >= 1", name="title_ar_not_blank"),
        CheckConstraint("length(trim(title_en)) >= 1", name="title_en_not_blank"),
        CheckConstraint("length(trim(summary_ar)) >= 1", name="summary_ar_not_blank"),
        CheckConstraint("length(trim(summary_en)) >= 1", name="summary_en_not_blank"),
        CheckConstraint("length(trim(about_ar)) >= 1", name="about_ar_not_blank"),
        CheckConstraint("length(trim(about_en)) >= 1", name="about_en_not_blank"),
        CheckConstraint(_one_of("cover_kind", COVER_KINDS), name="cover_kind_known"),
        CheckConstraint(_one_of("status", COURSE_STATUSES), name="status_known"),
        CheckConstraint(
            "review_note IS NULL OR length(trim(review_note)) >= 1", name="review_note_not_blank"
        ),
        Index("ix_courses_status_display_order_slug", "status", "display_order", "slug"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    title_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    title_en: Mapped[str] = mapped_column(String(120), nullable=False)
    summary_ar: Mapped[str] = mapped_column(String(240), nullable=False)
    summary_en: Mapped[str] = mapped_column(String(240), nullable=False)
    about_ar: Mapped[str] = mapped_column(String(2000), nullable=False)
    about_en: Mapped[str] = mapped_column(String(2000), nullable=False)
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    cover_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="draft")
    display_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    review_note: Mapped[str | None] = mapped_column(String(500))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL")
    )


class Lesson(Base):
    """One video of a course; positions run 1..N without gaps."""

    __tablename__ = "lessons"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 500", name="position_in_range"),
        CheckConstraint("length(trim(title_ar)) >= 1", name="title_ar_not_blank"),
        CheckConstraint("length(trim(title_en)) >= 1", name="title_en_not_blank"),
        CheckConstraint("duration_seconds BETWEEN 1 AND 43200", name="duration_in_range"),
        UniqueConstraint("course_id", "position"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    title_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    title_en: Mapped[str] = mapped_column(String(120), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    video_url: Mapped[str | None] = mapped_column(String(2048))


class CourseTopic(Base):
    """A topic level a course feeds ("part of")."""

    __tablename__ = "course_topics"
    __table_args__ = (
        PrimaryKeyConstraint("course_id", "topic_id", "level"),
        CheckConstraint(_one_of("level", LEVELS), name="level_known"),
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[str] = mapped_column(String(16), nullable=False)


class CourseEnrollment(Base):
    """A student tracking a course; `completed_at` is set when the last lesson is finished."""

    __tablename__ = "course_enrollments"
    __table_args__ = (
        PrimaryKeyConstraint("account_id", "course_id"),
        Index("ix_course_enrollments_tracked_at", "tracked_at"),
    )

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False
    )
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tracked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LessonCompletion(Base):
    """A lesson an account finished."""

    __tablename__ = "lesson_completions"
    __table_args__ = (
        PrimaryKeyConstraint("account_id", "lesson_id"),
        Index("ix_lesson_completions_finished_at", "finished_at"),
    )

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False
    )
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
