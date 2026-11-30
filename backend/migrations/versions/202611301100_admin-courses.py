"""admin-content (course-approval): the admin's review of a course on `courses`.

Revision ID: 202611301100_admin_courses
Revises: 202611301000_admin_contributions
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611301100_admin_courses"
down_revision: str | None = "202611301000_admin_contributions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("courses", sa.Column("review_note", sa.String(length=500), nullable=True))
    op.add_column("courses", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("courses", sa.Column("reviewed_by_account_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        "fk_courses_reviewed_by_account_id_account",
        "courses",
        "account",
        ["reviewed_by_account_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_courses_review_note_not_blank",
        "courses",
        "review_note IS NULL OR length(trim(review_note)) >= 1",
    )


def downgrade() -> None:
    op.drop_constraint("ck_courses_review_note_not_blank", "courses", type_="check")
    op.drop_constraint("fk_courses_reviewed_by_account_id_account", "courses", type_="foreignkey")
    op.drop_column("courses", "reviewed_by_account_id")
    op.drop_column("courses", "reviewed_at")
    op.drop_column("courses", "review_note")
