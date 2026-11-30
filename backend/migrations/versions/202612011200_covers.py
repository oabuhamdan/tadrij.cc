"""any-field: a cover URL replaces the fixed `cover_kind` on paths and courses.

Revision ID: 202612011200_covers
Revises: 202611301300_fields
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612011200_covers"
down_revision: str | None = "202611301300_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COVER_KINDS = "'web', 'js', 'git', 'react', 'node', 'sql', 'python', 'bi', 'mobile', 'deploy'"
TABLES = ("paths", "courses")  # each has a `<table>_cover_kind_backup` while upgraded


def upgrade() -> None:
    for table in TABLES:
        _back_up_cover_kinds(table)
        op.add_column(table, sa.Column("cover_url", sa.String(length=2048), nullable=True))
        op.drop_constraint("cover_kind_known", table, type_="check")
        op.drop_column(table, "cover_kind")


def _back_up_cover_kinds(table: str) -> None:
    """Keep each row's original kind so `downgrade` restores it exactly.

    Nothing in the app reads these tables; only `downgrade` does, and then drops them.
    """
    backup = f"{table}_cover_kind_backup"
    op.create_table(
        backup,
        sa.Column("row_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("cover_kind", sa.String(length=16), nullable=False),
        sa.PrimaryKeyConstraint("row_id", name=f"pk_{backup}"),
    )
    op.execute(f"INSERT INTO {backup} (row_id, cover_kind) SELECT id, cover_kind FROM {table}")  # noqa: S608  (table is a constant above)


def downgrade() -> None:
    for table in TABLES:
        backup = f"{table}_cover_kind_backup"
        op.add_column(table, sa.Column("cover_kind", sa.String(length=16), nullable=True))
        op.execute(
            f"UPDATE {table} SET cover_kind = COALESCE("  # noqa: S608
            f"(SELECT b.cover_kind FROM {backup} b WHERE b.row_id = {table}.id), 'web')"
        )
        op.drop_table(backup)
        op.alter_column(table, "cover_kind", nullable=False)
        op.create_check_constraint("cover_kind_known", table, f"cover_kind IN ({COVER_KINDS})")
        op.drop_column(table, "cover_url")
