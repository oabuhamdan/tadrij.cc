"""The `trainers` table: a trainer's public profile, separate from any account (ADR 0005)."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Identity, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

SLUG_PATTERN = "^[a-z0-9]+(-[a-z0-9]+)*$"


class Trainer(Base):
    """A trainer who curates paths; item 10 (`trainers`) extends this table."""

    __tablename__ = "trainers"
    __table_args__ = (
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_format"),
        CheckConstraint("length(trim(name_ar)) >= 1", name="name_ar_not_blank"),
        CheckConstraint("length(trim(name_en)) >= 1", name="name_en_not_blank"),
        CheckConstraint(
            "portrait IS NULL OR portrait IN ('p01','p02','p03','p04','p05','p06',"
            "'p07','p08','p09','p10','p11','p12')",
            name="portrait_known",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name_ar: Mapped[str] = mapped_column(String(80), nullable=False)
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    portrait: Mapped[str | None] = mapped_column(String(3))
    photo: Mapped[str | None] = mapped_column(String(2048))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
