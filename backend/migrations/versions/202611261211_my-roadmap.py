"""my-roadmap: level completions and fork choices per account.

Revision ID: 202611261211_my_roadmap
Revises: 202611251000_onboarding
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611261211_my_roadmap"
down_revision: str | None = "202611251100_admin_invitations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "level_completion",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("depth", sa.SmallInteger(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "depth BETWEEN 1 AND 3", name=op.f("ck_level_completion_depth_in_range")
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_level_completion_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name=op.f("fk_level_completion_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "account_id", "topic_id", "depth", name=op.f("pk_level_completion")
        ),
    )
    op.create_index("ix_level_completion_topic_id", "level_completion", ["topic_id"])

    op.create_table(
        "fork_choice",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("fork_topic_id", sa.Integer(), nullable=False),
        sa.Column("chosen_topic_id", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "chosen_topic_id <> fork_topic_id", name=op.f("ck_fork_choice_not_itself")
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_fork_choice_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["fork_topic_id"],
            ["topics.id"],
            name=op.f("fk_fork_choice_fork_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["chosen_topic_id"],
            ["topics.id"],
            name=op.f("fk_fork_choice_chosen_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("account_id", "fork_topic_id", name=op.f("pk_fork_choice")),
    )
    op.create_index("ix_fork_choice_chosen_topic_id", "fork_choice", ["chosen_topic_id"])
    op.create_index("ix_fork_choice_fork_topic_id", "fork_choice", ["fork_topic_id"])


def downgrade() -> None:
    op.drop_index("ix_fork_choice_fork_topic_id", table_name="fork_choice")
    op.drop_index("ix_fork_choice_chosen_topic_id", table_name="fork_choice")
    op.drop_table("fork_choice")
    op.drop_index("ix_level_completion_topic_id", table_name="level_completion")
    op.drop_table("level_completion")
