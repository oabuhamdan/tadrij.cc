"""Tables of my roadmap: the levels a learner completed and the branch chosen at each fork."""

from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class LevelCompletion(Base):
    """A learner finished one level of a topic (CONTEXT.md "Level completion"); stored, never
    derived from the target depth."""

    __tablename__ = "level_completion"
    __table_args__ = (
        CheckConstraint("depth BETWEEN 1 AND 3", name="depth_in_range"),
        Index("ix_level_completion_topic_id", "topic_id"),
    )

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    depth: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ForkChoice(Base):
    """The branch a learner chose at a fork. That the chosen topic follows the fork in the same
    path is enforced by the service."""

    __tablename__ = "fork_choice"
    __table_args__ = (
        CheckConstraint("chosen_topic_id <> fork_topic_id", name="not_itself"),
        Index("ix_fork_choice_chosen_topic_id", "chosen_topic_id"),
        Index("ix_fork_choice_fork_topic_id", "fork_topic_id"),
    )

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    fork_topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    chosen_topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
