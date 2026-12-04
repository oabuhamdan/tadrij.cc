"""account-email: `account.email_verified_at` and the `account_identity` table (ADR 0016).

Every account that exists today counts as verified (grandfathered at its creation time).

Revision ID: 202612041200_account_email
Revises: 202612041200_depth_maps
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612041200_account_email"
down_revision: str | None = "202612041200_depth_maps"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "account", sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.execute("UPDATE account SET email_verified_at = created_at")
    op.create_table(
        "account_identity",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("provider", sa.String(length=16), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "provider IN ('google')", name=op.f("ck_account_identity_provider_known")
        ),
        sa.CheckConstraint(
            "char_length(subject) BETWEEN 1 AND 255",
            name=op.f("ck_account_identity_subject_length"),
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_account_identity_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account_identity")),
        sa.UniqueConstraint(
            "provider", "subject", name=op.f("uq_account_identity_provider_subject")
        ),
    )
    op.create_index(
        op.f("ix_account_identity_account_id"), "account_identity", ["account_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_account_identity_account_id"), table_name="account_identity")
    op.drop_table("account_identity")
    op.drop_column("account", "email_verified_at")
