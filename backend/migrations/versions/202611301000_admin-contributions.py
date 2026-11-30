"""admin-contributions: the `contribution_reports` table.

Revision ID: 202611301000_admin_contributions
Revises: 202611281500_review
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611301000_admin_contributions"
down_revision: str | None = "202611281500_review"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "contribution_reports",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("contribution_id", sa.Integer(), nullable=False),
        sa.Column("reporter_account_id", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolution", sa.String(length=8), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by_account_id", sa.BigInteger(), nullable=True),
        sa.CheckConstraint(
            "length(trim(reason)) >= 5", name="ck_contribution_reports_reason_min_length"
        ),
        sa.CheckConstraint(
            "resolution IN ('hidden', 'kept')", name="ck_contribution_reports_resolution_known"
        ),
        sa.CheckConstraint(
            "(resolution IS NULL) = (resolved_at IS NULL)",
            name="ck_contribution_reports_resolved_together",
        ),
        sa.ForeignKeyConstraint(
            ["contribution_id"],
            ["contributions.id"],
            name="fk_contribution_reports_contribution_id_contributions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reporter_account_id"],
            ["account.id"],
            name="fk_contribution_reports_reporter_account_id_account",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by_account_id"],
            ["account.id"],
            name="fk_contribution_reports_resolved_by_account_id_account",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_contribution_reports"),
        sa.UniqueConstraint(
            "contribution_id",
            "reporter_account_id",
            name="uq_contribution_reports_contribution_id_reporter_account_id",
        ),
    )
    op.create_index(
        "ix_contribution_reports_resolution_created_at",
        "contribution_reports",
        ["resolution", "created_at"],
    )
    op.create_index(
        "ix_contribution_reports_contribution_id", "contribution_reports", ["contribution_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_contribution_reports_contribution_id", table_name="contribution_reports")
    op.drop_index(
        "ix_contribution_reports_resolution_created_at", table_name="contribution_reports"
    )
    op.drop_table("contribution_reports")
