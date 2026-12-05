"""ai-paths: the `ai_path_setting` switch, off by default (ADR 0017).

Revision ID: 202612051000_ai_paths
Revises: 202612041200_account_email
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612051000_ai_paths"
down_revision: str | None = "202612041200_account_email"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_path_setting",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by_account_id", sa.BigInteger(), nullable=True),
        sa.CheckConstraint("id = 1", name=op.f("ck_ai_path_setting_single_row")),
        sa.ForeignKeyConstraint(
            ["updated_by_account_id"],
            ["account.id"],
            name=op.f("fk_ai_path_setting_updated_by_account_id_account"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_path_setting")),
    )
    op.create_index(
        "ix_ai_path_setting_updated_by_account_id",
        "ai_path_setting",
        ["updated_by_account_id"],
    )
    # Production runs migrations, not seeds: the switch starts off.
    op.execute(
        "INSERT INTO ai_path_setting (id, enabled, updated_at) VALUES (1, false, now()) "
        "ON CONFLICT (id) DO NOTHING"
    )


def downgrade() -> None:
    op.drop_index("ix_ai_path_setting_updated_by_account_id", table_name="ai_path_setting")
    op.drop_table("ai_path_setting")
