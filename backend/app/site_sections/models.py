"""The `site_section` table: one row per public section with its switch and menu position."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# ADR 0015: the eight keys; keep in step with `keys.SectionKey` and the migration.
KEY_CHECK = (
    "key IN ('roadmaps','courses','live','calendar','trainers','contact','community',"
    "'missing-arabic')"
)


class SiteSection(Base):
    """A public section an admin can switch off; Roadmaps can never be hidden."""

    __tablename__ = "site_section"
    __table_args__ = (
        CheckConstraint(KEY_CHECK, name="key_known"),
        CheckConstraint("key <> 'roadmaps' OR visible", name="roadmaps_visible"),
        CheckConstraint("position BETWEEN 1 AND 20", name="position_range"),
        Index("ix_site_section_updated_by_account_id", "updated_by_account_id"),
    )

    key: Mapped[str] = mapped_column(String(16), primary_key=True)
    visible: Mapped[bool] = mapped_column(Boolean, nullable=False)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_by_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL"), nullable=True
    )
