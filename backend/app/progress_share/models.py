"""The `progress_card` table: one row means a learner shares their progress on a path."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

TOKEN_LENGTH = 22
TOKEN_PATTERN = r"^[A-Za-z0-9_-]{22}$"  # noqa: S105  (a regular expression, not a secret)


class ProgressCard(Base):
    """A public progress card (CONTEXT.md "Progress card"). No row means sharing is off;
    revoking deletes the row, so the old token is gone for good. The unique `(account_id,
    path_id)` makes one card per learner and path; the `account_id` is the unique constraint's
    leading column, so it is indexed too."""

    __tablename__ = "progress_card"
    __table_args__ = (
        CheckConstraint(f"token ~ '{TOKEN_PATTERN}'", name="token_format"),
        UniqueConstraint("account_id", "path_id"),
        Index("ix_progress_card_path_id", "path_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False
    )
    path_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("paths.id", ondelete="CASCADE"), nullable=False
    )
    token: Mapped[str] = mapped_column(CHAR(TOKEN_LENGTH), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
