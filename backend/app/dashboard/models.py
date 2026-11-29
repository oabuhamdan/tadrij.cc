"""Table of the dashboard: the student's weekly goal."""

from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class WeeklyGoal(Base):
    """Hours per week an account aims to learn (CONTEXT.md "Weekly goal"): 2, 4 or 6."""

    __tablename__ = "weekly_goal"
    __table_args__ = (CheckConstraint("hours IN (2, 4, 6)", name="hours_in_choices"),)

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    hours: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
