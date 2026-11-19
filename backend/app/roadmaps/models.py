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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.trainers.models import SLUG_PATTERN, Trainer

COVER_KINDS = ("web", "js", "git", "react", "node", "sql", "python", "bi", "mobile", "deploy")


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
        CheckConstraint(_one_of("cover_kind", COVER_KINDS), name="cover_kind_known"),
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
    cover_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("trainers.id", ondelete="RESTRICT"), index=True
    )
    hours_essentials: Mapped[int | None] = mapped_column(SmallInteger)
    hours_practitioner: Mapped[int | None] = mapped_column(SmallInteger)
    hours_mastery: Mapped[int | None] = mapped_column(SmallInteger)
    display_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    owner: Mapped[Trainer | None] = relationship(lazy="raise")
