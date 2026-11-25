"""contributions: community contributions and their useful votes (item `contributions`).

Revision ID: 202611201300_contributions
Revises: 202611201100_roadmap_map_topic
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611201300_contributions"
down_revision: str | None = "202611201100_roadmap_map_topic"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KINDS = "'article', 'video', 'exercise', 'book', 'cheatsheet'"
STATUSES = "'in_review', 'accepted', 'changes_requested', 'duplicate', 'snoozed', 'declined'"
OPEN = "('in_review', 'accepted', 'changes_requested', 'snoozed')"


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_contributions_{name}"))


def upgrade() -> None:
    op.create_table(
        "contributions",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("depth", sa.SmallInteger(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="in_review", nullable=False),
        sa.Column("reviewer_note", sa.String(length=500), nullable=True),
        sa.Column("reviewed_by_account_id", sa.BigInteger(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resubmitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hidden_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("useful_count", sa.Integer(), server_default="0", nullable=False),
        _check("depth BETWEEN 1 AND 3", "depth_in_range"),
        _check(f"kind IN ({KINDS})", "kind_known"),
        _check(f"status IN ({STATUSES})", "status_known"),
        _check("length(trim(title)) >= 3", "title_min_length"),
        _check("length(trim(reason)) >= 5", "reason_min_length"),
        _check("reviewer_note IS NULL OR length(trim(reviewer_note)) >= 1", "note_not_blank"),
        _check("useful_count >= 0", "useful_count_not_negative"),
        _check(
            "status NOT IN ('declined', 'changes_requested') OR reviewer_note IS NOT NULL",
            "note_with_refusal",
        ),
        _check(
            "status NOT IN ('accepted', 'declined', 'duplicate') OR decided_at IS NOT NULL",
            "decided_has_date",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_contributions_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name=op.f("fk_contributions_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_account_id"],
            ["account.id"],
            name=op.f("fk_contributions_reviewed_by_account_id_account"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_contributions")),
    )
    op.create_index(
        "ix_contributions_account_id_submitted_at", "contributions", ["account_id", "submitted_at"]
    )
    op.create_index(
        "ix_contributions_topic_id_depth_status_decided_at",
        "contributions",
        ["topic_id", "depth", "status", "decided_at"],
    )
    op.create_index("ix_contributions_status_decided_at", "contributions", ["status", "decided_at"])
    op.create_index(
        "uq_contributions_open_url",
        "contributions",
        ["topic_id", "depth", "url"],
        unique=True,
        postgresql_where=sa.text(f"status IN {OPEN}"),
    )

    op.create_table(
        "contribution_votes",
        sa.Column("contribution_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["contribution_id"],
            ["contributions.id"],
            name=op.f("fk_contribution_votes_contribution_id_contributions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_contribution_votes_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "contribution_id", "account_id", name=op.f("pk_contribution_votes")
        ),
    )
    op.create_index(op.f("ix_contribution_votes_account_id"), "contribution_votes", ["account_id"])


def downgrade() -> None:
    op.drop_table("contribution_votes")
    op.drop_table("contributions")
