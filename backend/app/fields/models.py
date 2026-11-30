"""The `fields` table: a subject area that groups paths and trainers (ADR 0010)."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Identity, Index, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

SLUG_PATTERN = "^[a-z0-9]+(-[a-z0-9]+)*$"


class Field(Base):
    """A field with its English and Arabic name; deleted only while no path or trainer uses it."""

    __tablename__ = "fields"
    __table_args__ = (
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_format"),
        CheckConstraint("length(trim(name_ar)) >= 1", name="name_ar_not_blank"),
        CheckConstraint("length(trim(name_en)) >= 1", name="name_en_not_blank"),
        Index("ix_fields_display_order_slug", "display_order", "slug"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name_ar: Mapped[str] = mapped_column(String(60), nullable=False)
    name_en: Mapped[str] = mapped_column(String(60), nullable=False)
    display_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
