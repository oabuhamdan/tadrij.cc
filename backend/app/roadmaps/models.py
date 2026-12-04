"""The `paths` table: a learning path as the catalogue lists it."""

from datetime import datetime

from sqlalchemy import (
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.fields.models import Field
from app.trainers.models import SLUG_PATTERN, Trainer


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Path(Base):
    """A learning path; `hours_*` are the owner's estimate of the time per depth."""

    __tablename__ = "paths"
    __table_args__ = (
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_format"),
        CheckConstraint("length(trim(title_ar)) >= 1", name="title_ar_not_blank"),
        CheckConstraint("length(trim(title_en)) >= 1", name="title_en_not_blank"),
        CheckConstraint("length(trim(summary_ar)) >= 1", name="summary_ar_not_blank"),
        CheckConstraint("length(trim(summary_en)) >= 1", name="summary_en_not_blank"),
        CheckConstraint(_one_of("status", ("draft", "coming_soon", "live")), name="status_known"),
        CheckConstraint(
            "audience IS NULL OR " + _one_of("audience", ("beginner", "intermediate", "advanced")),
            name="audience_known",
        ),
        CheckConstraint(
            "status <> 'live' OR (owner_id IS NOT NULL AND audience IS NOT NULL"
            " AND hours_essentials IS NOT NULL AND hours_practitioner IS NOT NULL"
            " AND hours_mastery IS NOT NULL)",
            name="live_is_complete",
        ),
        CheckConstraint(
            "(hours_essentials IS NULL AND hours_practitioner IS NULL AND hours_mastery IS NULL)"
            " OR (hours_essentials IS NOT NULL AND hours_practitioner IS NOT NULL"
            " AND hours_mastery IS NOT NULL"
            " AND 1 <= hours_essentials AND hours_essentials <= hours_practitioner"
            " AND hours_practitioner <= hours_mastery AND hours_mastery <= 2000)",
            name="hours_grow_with_depth",
        ),
        CheckConstraint(
            "backup_owner_id IS NULL OR (owner_id IS NOT NULL AND backup_owner_id <> owner_id)",
            name="backup_distinct",
        ),
        Index("ix_paths_status_display_order_slug", "status", "display_order", "slug"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    title_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    title_en: Mapped[str] = mapped_column(String(120), nullable=False)
    summary_ar: Mapped[str] = mapped_column(String(400), nullable=False)
    summary_en: Mapped[str] = mapped_column(String(400), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    audience: Mapped[str | None] = mapped_column(String(16))
    cover_url: Mapped[str | None] = mapped_column(String(2048))
    field_id: Mapped[int] = mapped_column(
        ForeignKey("fields.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("trainers.id", ondelete="RESTRICT"), index=True
    )
    backup_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("trainers.id", ondelete="SET NULL"), index=True
    )
    hours_essentials: Mapped[int | None] = mapped_column(SmallInteger)
    hours_practitioner: Mapped[int | None] = mapped_column(SmallInteger)
    hours_mastery: Mapped[int | None] = mapped_column(SmallInteger)
    display_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    owner: Mapped[Trainer | None] = relationship(lazy="raise", foreign_keys=[owner_id])
    field: Mapped[Field] = relationship(lazy="raise")


class Topic(Base):
    """A stop on a path; alternatives after a fork share a `step` (spec "Feature 2")."""

    __tablename__ = "topics"
    __table_args__ = (
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_format"),
        CheckConstraint(_one_of("kind", ("topic", "fork", "milestone")), name="kind_known"),
        CheckConstraint("length(trim(title_ar)) >= 1", name="title_ar_not_blank"),
        CheckConstraint("length(trim(title_en)) >= 1", name="title_en_not_blank"),
        CheckConstraint("length(trim(short_title_ar)) >= 1", name="short_title_ar_not_blank"),
        CheckConstraint("length(trim(short_title_en)) >= 1", name="short_title_en_not_blank"),
        CheckConstraint("step BETWEEN 1 AND 200", name="step_in_range"),
        CheckConstraint("step_position BETWEEN 1 AND 20", name="step_position_in_range"),
        CheckConstraint("from_depth BETWEEN 1 AND 3", name="from_depth_in_range"),
        CheckConstraint("kind = 'topic' OR from_depth = 1", name="from_depth_topics_only"),
        UniqueConstraint("path_id", "slug"),
        # Deferrable so one transaction can renumber a path's steps (path editor, `layout`).
        UniqueConstraint(
            "path_id", "step", "step_position", deferrable=True, initially="IMMEDIATE"
        ),
        Index(
            "ix_topics_path_id_kind_step_step_position", "path_id", "kind", "step", "step_position"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    path_id: Mapped[int] = mapped_column(ForeignKey("paths.id", ondelete="CASCADE"), nullable=False)
    slug: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False, server_default="topic")
    title_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    title_en: Mapped[str] = mapped_column(String(120), nullable=False)
    short_title_ar: Mapped[str] = mapped_column(String(60), nullable=False)
    short_title_en: Mapped[str] = mapped_column(String(60), nullable=False)
    step: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    step_position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    # depth-maps: the shallowest depth (1..3) at which a topic is on the map; 1 = every depth.
    from_depth: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="1")
