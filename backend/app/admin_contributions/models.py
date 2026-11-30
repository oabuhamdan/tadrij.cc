"""Table `contribution_reports`: one learner's note that an accepted contribution should go."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

RESOLUTIONS = ("hidden", "kept")


class ContributionReport(Base):
    """A report is open until an admin resolves it as `hidden` or `kept` (CONTEXT.md "Report").

    The reporter is stored for the one-report-per-account rule and is never returned by any route.
    """

    __tablename__ = "contribution_reports"
    __table_args__ = (
        CheckConstraint("length(trim(reason)) >= 5", name="reason_min_length"),
        CheckConstraint("resolution IN ('hidden', 'kept')", name="resolution_known"),
        CheckConstraint("(resolution IS NULL) = (resolved_at IS NULL)", name="resolved_together"),
        UniqueConstraint("contribution_id", "reporter_account_id"),
        Index("ix_contribution_reports_resolution_created_at", "resolution", "created_at"),
        Index("ix_contribution_reports_contribution_id", "contribution_id"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    contribution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("contributions.id", ondelete="CASCADE"), nullable=False
    )
    reporter_account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False
    )
    reason: Mapped[str] = mapped_column(String(300), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolution: Mapped[str | None] = mapped_column(String(8))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_by_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL")
    )
