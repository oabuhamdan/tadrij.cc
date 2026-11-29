"""dashboard: the weekly goal table.

Revision ID: 202611291200_dashboard
Revises: 202611281000_path_editor
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611291200_dashboard"
down_revision: str | None = "202611281000_path_editor"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "weekly_goal",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("hours", sa.SmallInteger(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("hours IN (2, 4, 6)", name=op.f("ck_weekly_goal_hours_in_choices")),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_weekly_goal_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("account_id", name=op.f("pk_weekly_goal")),
    )


def downgrade() -> None:
    op.drop_table("weekly_goal")
