"""roadmaps_topics: the stops of a path (the `topics` table).

Revision ID: 202611181300_roadmaps_topics
Revises: 202611181200_roadmaps
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611181300_roadmaps_topics"
down_revision: str | None = "202611181200_roadmaps"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SLUG = "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'"


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def upgrade() -> None:
    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=16), server_default="topic", nullable=False),
        sa.Column("title_ar", sa.String(length=120), nullable=False),
        sa.Column("title_en", sa.String(length=120), nullable=False),
        sa.Column("short_title_ar", sa.String(length=60), nullable=False),
        sa.Column("short_title_en", sa.String(length=60), nullable=False),
        sa.Column("step", sa.SmallInteger(), nullable=False),
        sa.Column("step_position", sa.SmallInteger(), nullable=False),
        _check(SLUG, "topics_slug_format"),
        _check("kind IN ('topic', 'fork', 'milestone')", "topics_kind_known"),
        _check("length(trim(title_ar)) >= 1", "topics_title_ar_not_blank"),
        _check("length(trim(title_en)) >= 1", "topics_title_en_not_blank"),
        _check("length(trim(short_title_ar)) >= 1", "topics_short_title_ar_not_blank"),
        _check("length(trim(short_title_en)) >= 1", "topics_short_title_en_not_blank"),
        _check("step BETWEEN 1 AND 200", "topics_step_in_range"),
        _check("step_position BETWEEN 1 AND 20", "topics_step_position_in_range"),
        sa.ForeignKeyConstraint(
            ["path_id"], ["paths.id"], name=op.f("fk_topics_path_id_paths"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_topics")),
        sa.UniqueConstraint("path_id", "slug", name=op.f("uq_topics_path_id_slug")),
        sa.UniqueConstraint(
            "path_id", "step", "step_position", name=op.f("uq_topics_path_id_step_step_position")
        ),
    )
    op.create_index(
        "ix_topics_path_id_kind_step_step_position",
        "topics",
        ["path_id", "kind", "step", "step_position"],
    )


def downgrade() -> None:
    op.drop_index("ix_topics_path_id_kind_step_step_position", table_name="topics")
    op.drop_table("topics")
