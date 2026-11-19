"""roadmaps: trainers and paths (the catalogue's tables).

Revision ID: 202611181200_roadmaps
Revises: 202611172102_scaffold
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611181200_roadmaps"
down_revision: str | None = "202611172102_scaffold"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SLUG = "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'"
COVERS = "'web','js','git','react','node','sql','python','bi','mobile','deploy'"
PORTRAITS = ",".join(f"'p{n:02d}'" for n in range(1, 13))


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def upgrade() -> None:
    op.create_table(
        "trainers",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name_ar", sa.String(length=80), nullable=False),
        sa.Column("name_en", sa.String(length=80), nullable=False),
        sa.Column("portrait", sa.String(length=3), nullable=True),
        sa.Column("photo", sa.String(length=2048), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        _check(SLUG, "trainers_slug_format"),
        _check("length(trim(name_ar)) >= 1", "trainers_name_ar_not_blank"),
        _check("length(trim(name_en)) >= 1", "trainers_name_en_not_blank"),
        _check(f"portrait IS NULL OR portrait IN ({PORTRAITS})", "trainers_portrait_known"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trainers")),
        sa.UniqueConstraint("slug", name=op.f("uq_trainers_slug")),
    )
    op.create_table(
        "paths",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("title_ar", sa.String(length=120), nullable=False),
        sa.Column("title_en", sa.String(length=120), nullable=False),
        sa.Column("summary_ar", sa.String(length=400), nullable=False),
        sa.Column("summary_en", sa.String(length=400), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("audience", sa.String(length=16), nullable=True),
        sa.Column("cover_kind", sa.String(length=16), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=True),
        sa.Column("hours_essentials", sa.SmallInteger(), nullable=True),
        sa.Column("hours_practitioner", sa.SmallInteger(), nullable=True),
        sa.Column("hours_mastery", sa.SmallInteger(), nullable=True),
        sa.Column("display_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        _check(SLUG, "paths_slug_format"),
        _check("length(trim(title_ar)) >= 1", "paths_title_ar_not_blank"),
        _check("length(trim(title_en)) >= 1", "paths_title_en_not_blank"),
        _check("length(trim(summary_ar)) >= 1", "paths_summary_ar_not_blank"),
        _check("length(trim(summary_en)) >= 1", "paths_summary_en_not_blank"),
        _check("status IN ('draft', 'coming_soon', 'live')", "paths_status_known"),
        _check(
            "audience IS NULL OR audience IN ('beginner', 'intermediate', 'advanced')",
            "paths_audience_known",
        ),
        _check(f"cover_kind IN ({COVERS})".replace(",'", ", '"), "paths_cover_kind_known"),
        _check(
            "status <> 'live' OR (owner_id IS NOT NULL AND audience IS NOT NULL"
            " AND hours_essentials IS NOT NULL AND hours_practitioner IS NOT NULL"
            " AND hours_mastery IS NOT NULL)",
            "paths_live_is_complete",
        ),
        _check(
            "(hours_essentials IS NULL AND hours_practitioner IS NULL AND hours_mastery IS NULL)"
            " OR (hours_essentials IS NOT NULL AND hours_practitioner IS NOT NULL"
            " AND hours_mastery IS NOT NULL"
            " AND 1 <= hours_essentials AND hours_essentials <= hours_practitioner"
            " AND hours_practitioner <= hours_mastery AND hours_mastery <= 2000)",
            "paths_hours_grow_with_depth",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["trainers.id"],
            name=op.f("fk_paths_owner_id_trainers"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_paths")),
        sa.UniqueConstraint("slug", name=op.f("uq_paths_slug")),
    )
    op.create_index(op.f("ix_paths_owner_id"), "paths", ["owner_id"])
    op.create_index(
        "ix_paths_status_display_order_slug", "paths", ["status", "display_order", "slug"]
    )


def downgrade() -> None:
    op.drop_index("ix_paths_status_display_order_slug", table_name="paths")
    op.drop_index(op.f("ix_paths_owner_id"), table_name="paths")
    op.drop_table("paths")
    op.drop_table("trainers")
