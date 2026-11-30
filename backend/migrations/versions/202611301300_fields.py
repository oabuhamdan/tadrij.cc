"""any-field: the `fields` table and a field on every path and trainer.

Revision ID: 202611301300_fields
Revises: 202611301200_admin_paths
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611301300_fields"
down_revision: str | None = "202611301200_admin_paths"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SPECIALTIES = "'frontend', 'backend', 'data', 'devops'"
SLUG_PATTERN = "^[a-z0-9]+(-[a-z0-9]+)*$"


def upgrade() -> None:
    op.create_table(
        "fields",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name_ar", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=60), nullable=False),
        sa.Column("display_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name=op.f("ck_fields_slug_format")),
        sa.CheckConstraint("length(trim(name_ar)) >= 1", name=op.f("ck_fields_name_ar_not_blank")),
        sa.CheckConstraint("length(trim(name_en)) >= 1", name=op.f("ck_fields_name_en_not_blank")),
        sa.PrimaryKeyConstraint("id", name="pk_fields"),
        sa.UniqueConstraint("slug", name="uq_fields_slug"),
    )
    op.create_index("ix_fields_display_order_slug", "fields", ["display_order", "slug"])
    op.execute(
        "INSERT INTO fields (slug, name_ar, name_en, display_order, created_at, updated_at)"
        " VALUES ('software', 'تطوير البرمجيات', 'Software development', 1, now(), now()),"
        " ('data', 'البيانات', 'Data', 2, now(), now())"
    )
    for table in ("paths", "trainers"):
        op.add_column(table, sa.Column("field_id", sa.Integer(), nullable=True))
    _backfill()
    for table in ("paths", "trainers"):
        op.alter_column(table, "field_id", nullable=False)
        op.create_foreign_key(
            f"fk_{table}_field_id_fields",
            table,
            "fields",
            ["field_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        op.create_index(f"ix_{table}_field_id", table, ["field_id"])
    _back_up_specialties()
    op.drop_constraint("specialty_known", "trainers", type_="check")
    op.drop_column("trainers", "specialty")


def _back_up_specialties() -> None:
    """Keep each trainer's original specialty so `downgrade` restores it exactly.

    Nothing in the app reads this table; only `downgrade` does, and then drops it.
    """
    op.create_table(
        "trainers_specialty_backup",
        sa.Column("trainer_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("specialty", sa.String(length=16), nullable=False),
        sa.PrimaryKeyConstraint("trainer_id", name="pk_trainers_specialty_backup"),
    )
    op.execute(
        "INSERT INTO trainers_specialty_backup (trainer_id, specialty)"
        " SELECT id, specialty FROM trainers"
    )


def _backfill() -> None:
    """Data paths and data trainers go to `data`, everything else to `software`."""
    op.execute(
        "UPDATE paths SET field_id = (SELECT id FROM fields WHERE slug ="
        " CASE WHEN paths.slug = 'data-analysis' OR paths.cover_kind IN ('sql', 'python', 'bi')"
        " THEN 'data' ELSE 'software' END)"
    )
    op.execute(
        "UPDATE trainers SET field_id = (SELECT id FROM fields WHERE slug ="
        " CASE WHEN trainers.specialty = 'data' THEN 'data' ELSE 'software' END)"
    )


def downgrade() -> None:
    op.add_column("trainers", sa.Column("specialty", sa.String(length=16), nullable=True))
    op.execute(
        "UPDATE trainers SET specialty = COALESCE("
        "(SELECT b.specialty FROM trainers_specialty_backup b WHERE b.trainer_id = trainers.id),"
        " CASE WHEN field_id = (SELECT id FROM fields WHERE slug = 'data')"
        " THEN 'data' ELSE 'frontend' END)"
    )
    op.drop_table("trainers_specialty_backup")
    op.alter_column("trainers", "specialty", nullable=False)
    op.create_check_constraint("specialty_known", "trainers", f"specialty IN ({SPECIALTIES})")
    for table in ("trainers", "paths"):
        op.drop_index(f"ix_{table}_field_id", table_name=table)
        op.drop_constraint(f"fk_{table}_field_id_fields", table, type_="foreignkey")
        op.drop_column(table, "field_id")
    op.drop_index("ix_fields_display_order_slug", table_name="fields")
    op.drop_table("fields")
