"""onboarding: saved target depth per account and path, and the first-run answers.

Revision ID: 202611251000_onboarding
Revises: 202611201100_roadmap_map_topic
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611251000_onboarding"
down_revision: str | None = "202611201100_roadmap_map_topic"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def upgrade() -> None:
    op.create_table(
        "path_target",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("depth", sa.SmallInteger(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        _check("depth BETWEEN 1 AND 3", "path_target_depth_in_range"),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_path_target_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["path_id"],
            ["paths.id"],
            name=op.f("fk_path_target_path_id_paths"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("account_id", "path_id", name=op.f("pk_path_target")),
    )
    op.create_index(op.f("ix_path_target_path_id"), "path_target", ["path_id"])

    op.create_table(
        "onboarding_answer",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("goal", sa.String(length=16), nullable=True),
        sa.Column("experience", sa.String(length=16), nullable=True),
        sa.Column("depth", sa.SmallInteger(), nullable=False),
        sa.Column("skipped", sa.Boolean(), nullable=False),
        sa.Column("path_id", sa.Integer(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        _check(
            "goal IS NULL OR goal IN ('web', 'data', 'mobile', 'ui', 'cloud', 'unsure')",
            "onboarding_answer_goal_known",
        ),
        _check(
            "experience IS NULL OR experience IN ('beginner', 'some', 'intermediate')",
            "onboarding_answer_experience_known",
        ),
        _check("depth BETWEEN 1 AND 3", "onboarding_answer_depth_in_range"),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_onboarding_answer_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["path_id"],
            ["paths.id"],
            name=op.f("fk_onboarding_answer_path_id_paths"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("account_id", name=op.f("pk_onboarding_answer")),
    )
    op.create_index(op.f("ix_onboarding_answer_path_id"), "onboarding_answer", ["path_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_onboarding_answer_path_id"), table_name="onboarding_answer")
    op.drop_table("onboarding_answer")
    op.drop_index(op.f("ix_path_target_path_id"), table_name="path_target")
    op.drop_table("path_target")
