"""ai-paths: the `ai_path_setting` switch (off by default), `ai_token`, `ai_path_call` (ADR 0017).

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

    op.add_column(
        "trainers", sa.Column("listed", sa.Boolean(), server_default="true", nullable=False)
    )
    _create_token_tables()


def _create_token_tables() -> None:
    op.create_table(
        "ai_token",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("admin_account_id", sa.BigInteger(), nullable=False),
        sa.Column("label", sa.String(length=60), nullable=False),
        sa.Column("token_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("token_prefix", sa.String(length=12), nullable=False),
        sa.Column("scope", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_account_id", sa.BigInteger(), nullable=True),
        sa.CheckConstraint("length(trim(label)) >= 1", name=op.f("ck_ai_token_label_not_blank")),
        sa.CheckConstraint("scope IN ('paths:create')", name=op.f("ck_ai_token_scope_known")),
        sa.CheckConstraint(
            "expires_at > created_at", name=op.f("ck_ai_token_expires_after_created")
        ),
        sa.ForeignKeyConstraint(
            ["admin_account_id"],
            ["account.id"],
            name=op.f("fk_ai_token_admin_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["revoked_by_account_id"],
            ["account.id"],
            name=op.f("fk_ai_token_revoked_by_account_id_account"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_token")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_ai_token_token_hash")),
    )
    op.create_index("ix_ai_token_admin_account_id", "ai_token", ["admin_account_id"])
    op.create_index("ix_ai_token_revoked_by_account_id", "ai_token", ["revoked_by_account_id"])
    op.create_index("ix_ai_token_created_at_id", "ai_token", ["created_at", "id"])
    op.create_table(
        "ai_path_call",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("token_id", sa.BigInteger(), nullable=True),
        sa.Column("path_id", sa.Integer(), nullable=True),
        sa.Column("tool", sa.String(length=32), nullable=False),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "tool IN ('list_fields', 'create_path')", name=op.f("ck_ai_path_call_tool_known")
        ),
        sa.CheckConstraint(
            "outcome IN ('created', 'listed', 'rejected', 'disabled')",
            name=op.f("ck_ai_path_call_outcome_known"),
        ),
        sa.ForeignKeyConstraint(
            ["token_id"],
            ["ai_token.id"],
            name=op.f("fk_ai_path_call_token_id_ai_token"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["path_id"],
            ["paths.id"],
            name=op.f("fk_ai_path_call_path_id_paths"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_path_call")),
    )
    op.create_index("ix_ai_path_call_created_at_id", "ai_path_call", ["created_at", "id"])
    op.create_index("ix_ai_path_call_token_id", "ai_path_call", ["token_id"])
    op.create_index("ix_ai_path_call_path_id", "ai_path_call", ["path_id"])


def downgrade() -> None:
    op.drop_table("ai_path_call")
    op.drop_table("ai_token")
    op.drop_column("trainers", "listed")
    op.drop_index("ix_ai_path_setting_updated_by_account_id", table_name="ai_path_setting")
    op.drop_table("ai_path_setting")
