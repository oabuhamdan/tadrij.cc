"""Tables of the community: `contributions` and the `contribution_votes` ("useful" marks)."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

KINDS = ("article", "video", "exercise", "book", "cheatsheet")
STATUSES = ("in_review", "accepted", "changes_requested", "duplicate", "snoozed", "declined")
OPEN_STATUSES = ("in_review", "accepted", "changes_requested", "snoozed")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Contribution(Base):
    """A resource a signed-in learner suggests for one level of a topic.

    `hidden_at` is set by an admin (item 20); `reviewer_note`, `decided_at` and
    `reviewed_by_account_id` and `snoozed_until` are written by the path owner's review (item 17).
    """

    __tablename__ = "contributions"
    __table_args__ = (
        CheckConstraint("depth BETWEEN 1 AND 3", name="depth_in_range"),
        CheckConstraint(_one_of("kind", KINDS), name="kind_known"),
        CheckConstraint(_one_of("status", STATUSES), name="status_known"),
        CheckConstraint("length(trim(title)) >= 3", name="title_min_length"),
        CheckConstraint("length(trim(reason)) >= 5", name="reason_min_length"),
        CheckConstraint(
            "reviewer_note IS NULL OR length(trim(reviewer_note)) >= 1", name="note_not_blank"
        ),
        CheckConstraint("useful_count >= 0", name="useful_count_not_negative"),
        CheckConstraint(
            "status NOT IN ('declined', 'changes_requested') OR reviewer_note IS NOT NULL",
            name="note_with_refusal",
        ),
        CheckConstraint(
            "status NOT IN ('accepted', 'declined', 'duplicate') OR decided_at IS NOT NULL",
            name="decided_has_date",
        ),
        CheckConstraint(
            "status <> 'snoozed' OR snoozed_until IS NOT NULL", name="snoozed_has_until"
        ),
        Index("ix_contributions_topic_id_status", "topic_id", "status"),
        Index("ix_contributions_account_id_submitted_at", "account_id", "submitted_at"),
        Index(
            "ix_contributions_topic_id_depth_status_decided_at",
            "topic_id",
            "depth",
            "status",
            "decided_at",
        ),
        Index("ix_contributions_status_decided_at", "status", "decided_at"),
        Index(
            "uq_contributions_open_url",
            "topic_id",
            "depth",
            "url",
            unique=True,
            postgresql_where=text(f"status IN {OPEN_STATUSES!r}"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False
    )
    depth: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    reason: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="in_review")
    reviewer_note: Mapped[str | None] = mapped_column(String(500))
    reviewed_by_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL")
    )
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    snoozed_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resubmitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    useful_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")


class ContributionVote(Base):
    """One account's "useful" mark on an accepted contribution; one per account."""

    __tablename__ = "contribution_votes"

    contribution_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("contributions.id", ondelete="CASCADE"), primary_key=True
    )
    account_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("account.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
