"""Tables of live training: `live_sessions`, their prep items and student registrations."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.trainers.models import SLUG_PATTERN

PLATFORMS = ("zoom", "teams")
LEVELS = ("essentials", "practitioner", "mastery")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class LiveSession(Base):
    """One scheduled live session of a path; `ends_at` is `starts_at` plus the duration."""

    __tablename__ = "live_sessions"
    __table_args__ = (
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_format"),
        CheckConstraint("length(trim(title_ar)) >= 1", name="title_ar_not_blank"),
        CheckConstraint("length(trim(title_en)) >= 1", name="title_en_not_blank"),
        CheckConstraint(
            "(description_ar IS NULL AND description_en IS NULL)"
            " OR (description_ar IS NOT NULL AND description_en IS NOT NULL"
            " AND length(trim(description_ar)) >= 1 AND length(trim(description_en)) >= 1)",
            name="description_both_or_none",
        ),
        CheckConstraint("duration_minutes BETWEEN 5 AND 480", name="duration_range"),
        CheckConstraint(_one_of("platform", PLATFORMS), name="platform_known"),
        CheckConstraint("join_url LIKE 'https://%'", name="join_url_is_https"),
        CheckConstraint(f"level IS NULL OR {_one_of('level', LEVELS)}", name="level_known"),
        CheckConstraint("level IS NULL OR topic_id IS NOT NULL", name="level_needs_topic"),
        CheckConstraint(
            "recording_url IS NULL OR recording_url LIKE 'https://%'", name="recording_is_https"
        ),
        Index("ix_live_sessions_starts_at", "starts_at"),
        Index("ix_live_sessions_path_id_starts_at", "path_id", "starts_at"),
        Index("ix_live_sessions_trainer_id_starts_at", "trainer_id", "starts_at"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    title_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    title_en: Mapped[str] = mapped_column(String(120), nullable=False)
    description_ar: Mapped[str | None] = mapped_column(String(600))
    description_en: Mapped[str | None] = mapped_column(String(600))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    platform: Mapped[str] = mapped_column(String(8), nullable=False)
    join_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainers.id", ondelete="RESTRICT"), nullable=False
    )
    path_id: Mapped[int] = mapped_column(
        ForeignKey("paths.id", ondelete="RESTRICT"), nullable=False
    )
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    level: Mapped[str | None] = mapped_column(String(12))
    recording_url: Mapped[str | None] = mapped_column(String(2048))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class LiveSessionPrepItem(Base):
    """One short "before the session" text of a session, in display order."""

    __tablename__ = "live_session_prep_items"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 10", name="position_range"),
        CheckConstraint("length(trim(text_ar)) >= 1", name="text_ar_not_blank"),
        CheckConstraint("length(trim(text_en)) >= 1", name="text_en_not_blank"),
        UniqueConstraint("session_id", "position"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("live_sessions.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    text_ar: Mapped[str] = mapped_column(String(200), nullable=False)
    text_en: Mapped[str] = mapped_column(String(200), nullable=False)


class LiveRegistration(Base):
    """A student's registration for a session; one per student and session."""

    __tablename__ = "live_registrations"
    __table_args__ = (
        UniqueConstraint("session_id", "account_id"),
        Index("ix_live_registrations_account_id_created_at", "account_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("live_sessions.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
