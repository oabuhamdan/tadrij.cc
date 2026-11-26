"""admin_users: trainers.user_id link and the date indexes the admin pages read.

Revision ID: 202611251000_admin_users
Revises: 202611201200_courses
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611251000_admin_users"
down_revision: str | None = "202611251000_onboarding"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("trainers", sa.Column("user_id", sa.BigInteger(), nullable=True))
    op.create_unique_constraint(op.f("uq_trainers_user_id"), "trainers", ["user_id"])
    op.create_foreign_key(
        op.f("fk_trainers_user_id_account"),
        "trainers",
        "account",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_account_created_at", "account", ["created_at"])
    op.create_index("ix_course_enrollments_tracked_at", "course_enrollments", ["tracked_at"])
    op.create_index("ix_lesson_completions_finished_at", "lesson_completions", ["finished_at"])


def downgrade() -> None:
    op.drop_index("ix_lesson_completions_finished_at", table_name="lesson_completions")
    op.drop_index("ix_course_enrollments_tracked_at", table_name="course_enrollments")
    op.drop_index("ix_account_created_at", table_name="account")
    op.drop_constraint(op.f("fk_trainers_user_id_account"), "trainers", type_="foreignkey")
    op.drop_constraint(op.f("uq_trainers_user_id"), "trainers", type_="unique")
    op.drop_column("trainers", "user_id")
