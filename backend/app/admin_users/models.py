"""The `trainer_invitation` table (spec feature 3 `trainer-invitations`, ADR 0007)."""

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
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class TrainerInvitation(Base):
    """An admin's emailed offer to become a trainer: one email, optionally one trainer profile.

    Only the SHA-256 of the mailed token is stored. At most one pending (not yet accepted)
    invitation exists per email; `accepted_at` is set once, under a row lock.
    """

    __tablename__ = "trainer_invitation"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lower_case"),
        CheckConstraint("char_length(email) BETWEEN 3 AND 254", name="email_length"),
        CheckConstraint("expires_at > created_at", name="expires_after_created"),
        Index(
            "uq_trainer_invitation_pending_email",
            "email",
            unique=True,
            postgresql_where=text("accepted_at IS NULL"),
        ),
        Index("ix_trainer_invitation_trainer_id", "trainer_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    token_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False, unique=True)
    trainer_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("trainers.id", ondelete="SET NULL")
    )
    invited_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
