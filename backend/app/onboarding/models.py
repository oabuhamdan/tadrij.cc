"""Tables of onboarding: the target depth per account and path, and the first-run answers."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

GOALS = ("web", "data", "mobile", "ui", "cloud", "unsure")
EXPERIENCES = ("beginner", "some", "intermediate")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class PathTarget(Base):
    """The depth an account aims for in a path (1 Essentials, 2 Practitioner, 3 Mastery)."""

    __tablename__ = "path_target"
    __table_args__ = (CheckConstraint("depth BETWEEN 1 AND 3", name="depth_in_range"),)

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    path_id: Mapped[int] = mapped_column(
        ForeignKey("paths.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    depth: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OnboardingAnswer(Base):
    """What an account answered in onboarding; one row per account, overwritten on a revisit."""

    __tablename__ = "onboarding_answer"
    __table_args__ = (
        CheckConstraint(f"goal IS NULL OR {_one_of('goal', GOALS)}", name="goal_known"),
        CheckConstraint(
            f"experience IS NULL OR {_one_of('experience', EXPERIENCES)}", name="experience_known"
        ),
        CheckConstraint("depth BETWEEN 1 AND 3", name="depth_in_range"),
    )

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    goal: Mapped[str | None] = mapped_column(String(16))
    experience: Mapped[str | None] = mapped_column(String(16))
    depth: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    skipped: Mapped[bool] = mapped_column(Boolean, nullable=False)
    path_id: Mapped[int | None] = mapped_column(
        ForeignKey("paths.id", ondelete="SET NULL"), index=True
    )
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
