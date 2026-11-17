"""scaffold: rate_limit_counter (used by the core rate limit).

Revision ID: 202611172102_scaffold
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611172102_scaffold"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rate_limit_counter",
        sa.Column("bucket", sa.String(length=64), nullable=False),
        sa.Column("client_key", sa.String(length=64), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hits", sa.Integer(), nullable=False),
        sa.CheckConstraint("hits >= 0", name=op.f("ck_rate_limit_counter_hits_non_negative")),
        sa.PrimaryKeyConstraint(
            "bucket", "client_key", "window_start", name=op.f("pk_rate_limit_counter")
        ),
    )
    op.create_index(
        op.f("ix_rate_limit_counter_window_start"), "rate_limit_counter", ["window_start"]
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_rate_limit_counter_window_start"), table_name="rate_limit_counter")
    op.drop_table("rate_limit_counter")
