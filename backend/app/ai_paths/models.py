"""The `ai_path_setting` table: one row, the admin switch for AI path creation (ADR 0017)."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AiPathSetting(Base):
    """The single row (id 1) saying whether an AI model may create paths; off by default."""

    __tablename__ = "ai_path_setting"
    __table_args__ = (
        CheckConstraint("id = 1", name="single_row"),
        Index("ix_ai_path_setting_updated_by_account_id", "updated_by_account_id"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_by_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL"), nullable=True
    )
