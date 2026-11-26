"""admin_users: the trainer_invitation table.

Revision ID: 202611251100_admin_invitations
Revises: 202611251000_admin_users
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611251100_admin_invitations"
down_revision: str | None = "202611251000_admin_users"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "trainer_invitation",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("token_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("trainer_id", sa.Integer(), nullable=True),
        sa.Column("invited_by", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "email = lower(email)", name=op.f("ck_trainer_invitation_email_lower_case")
        ),
        sa.CheckConstraint(
            "char_length(email) BETWEEN 3 AND 254", name=op.f("ck_trainer_invitation_email_length")
        ),
        sa.CheckConstraint(
            "expires_at > created_at", name=op.f("ck_trainer_invitation_expires_after_created")
        ),
        sa.ForeignKeyConstraint(
            ["trainer_id"],
            ["trainers.id"],
            name=op.f("fk_trainer_invitation_trainer_id_trainers"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["invited_by"],
            ["account.id"],
            name=op.f("fk_trainer_invitation_invited_by_account"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trainer_invitation")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_trainer_invitation_token_hash")),
    )
    op.create_index(
        "uq_trainer_invitation_pending_email",
        "trainer_invitation",
        ["email"],
        unique=True,
        postgresql_where=sa.text("accepted_at IS NULL"),
    )
    op.create_index("ix_trainer_invitation_trainer_id", "trainer_invitation", ["trainer_id"])


def downgrade() -> None:
    op.drop_index("ix_trainer_invitation_trainer_id", table_name="trainer_invitation")
    op.drop_index("uq_trainer_invitation_pending_email", table_name="trainer_invitation")
    op.drop_table("trainer_invitation")
