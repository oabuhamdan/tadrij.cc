"""auth-roles: account_role (spec item 3, feature 3 `roles`).

Revision ID: 202611192012_auth_roles
Revises: 202611191227_auth
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611192012_auth_roles"
down_revision: str | None = "202611191227_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "account_role",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('trainer', 'admin')", name=op.f("ck_account_role_role_known")),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_account_role_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("account_id", "role", name=op.f("pk_account_role")),
    )
    op.create_index(op.f("ix_account_role_role"), "account_role", ["role"])


def downgrade() -> None:
    op.drop_index(op.f("ix_account_role_role"), table_name="account_role")
    op.drop_table("account_role")
