"""admin-content (path-owners): the backup owner of a path.

Revision ID: 202611301200_admin_paths
Revises: 202611301100_admin_courses
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611301200_admin_paths"
down_revision: str | None = "202611301100_admin_courses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("paths", sa.Column("backup_owner_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_paths_backup_owner_id_trainers",
        "paths",
        "trainers",
        ["backup_owner_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_paths_backup_owner_id", "paths", ["backup_owner_id"])
    op.create_check_constraint(
        "ck_paths_backup_distinct",
        "paths",
        "backup_owner_id IS NULL OR (owner_id IS NOT NULL AND backup_owner_id <> owner_id)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_paths_backup_distinct", "paths", type_="check")
    op.drop_index("ix_paths_backup_owner_id", table_name="paths")
    op.drop_constraint("fk_paths_backup_owner_id_trainers", "paths", type_="foreignkey")
    op.drop_column("paths", "backup_owner_id")
