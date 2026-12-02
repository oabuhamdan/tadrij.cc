"""progress-card: the opt-in public progress card of one learner on one path.

Revision ID: 202612021200_progress_share
Revises: 202612011300_goal_path
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612021200_progress_share"
down_revision: str | None = "202612011300_goal_path"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "progress_card",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("token", sa.CHAR(length=22), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "token ~ '^[A-Za-z0-9_-]{22}$'", name=op.f("ck_progress_card_token_format")
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_progress_card_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["path_id"],
            ["paths.id"],
            name=op.f("fk_progress_card_path_id_paths"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_progress_card")),
        sa.UniqueConstraint("token", name=op.f("uq_progress_card_token")),
        sa.UniqueConstraint(
            "account_id", "path_id", name=op.f("uq_progress_card_account_id_path_id")
        ),
    )
    op.create_index("ix_progress_card_path_id", "progress_card", ["path_id"])


def downgrade() -> None:
    op.drop_index("ix_progress_card_path_id", table_name="progress_card")
    op.drop_table("progress_card")
