"""roadmap_map_topic: topic levels, outcomes, checklist, resources (item roadmap-map).

Revision ID: 202611201100_roadmap_map_topic
Revises: 202611201000_roadmap_map_path
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611201100_roadmap_map_topic"
down_revision: str | None = "202611201000_roadmap_map_path"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def _not_blank(table: str, *columns: str) -> list[sa.CheckConstraint]:
    return [_check(f"length(trim({c})) >= 1", f"{table}_{c}_not_blank") for c in columns]


def _fk(column: str, target: str, table: str) -> sa.ForeignKeyConstraint:
    parent = target.split(".")[0]
    return sa.ForeignKeyConstraint(
        [column],
        [target],
        name=op.f(f"fk_{table}_{column}_{parent}"),
        ondelete="CASCADE",
    )


def _text_child(table: str, parent_column: str, parent: str, max_position: int) -> None:
    """A (parent, position) table with bilingual text (outcomes, checklist, steps)."""
    op.create_table(
        table,
        sa.Column(parent_column, sa.Integer(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("text_ar", sa.String(length=200), nullable=False),
        sa.Column("text_en", sa.String(length=200), nullable=False),
        _check(f"position BETWEEN 1 AND {max_position}", f"{table}_position_in_range"),
        *_not_blank(table, "text_ar", "text_en"),
        _fk(parent_column, f"{parent}.id", table),
        sa.PrimaryKeyConstraint(parent_column, "position", name=op.f(f"pk_{table}")),
    )


def upgrade() -> None:
    op.create_table(
        "topic_levels",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("depth", sa.SmallInteger(), nullable=False),
        sa.Column("summary_ar", sa.String(length=300), nullable=False),
        sa.Column("summary_en", sa.String(length=300), nullable=False),
        sa.Column("hours", sa.SmallInteger(), nullable=False),
        _check("depth BETWEEN 1 AND 3", "topic_levels_depth_in_range"),
        _check("hours BETWEEN 1 AND 500", "topic_levels_hours_in_range"),
        *_not_blank("topic_levels", "summary_ar", "summary_en"),
        _fk("topic_id", "topics.id", "topic_levels"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_topic_levels")),
        sa.UniqueConstraint("topic_id", "depth", name=op.f("uq_topic_levels_topic_id_depth")),
    )
    _text_child("level_outcomes", "level_id", "topic_levels", 10)
    _text_child("level_checklist_items", "level_id", "topic_levels", 10)
    op.create_table(
        "resources",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("level_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("title_ar", sa.String(length=160), nullable=False),
        sa.Column("title_en", sa.String(length=160), nullable=False),
        sa.Column("meta_ar", sa.String(length=160), nullable=True),
        sa.Column("meta_en", sa.String(length=160), nullable=True),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("about_ar", sa.String(length=500), nullable=True),
        sa.Column("about_en", sa.String(length=500), nullable=True),
        sa.Column("done_when_ar", sa.String(length=300), nullable=True),
        sa.Column("done_when_en", sa.String(length=300), nullable=True),
        sa.Column("tip_ar", sa.String(length=300), nullable=True),
        sa.Column("tip_en", sa.String(length=300), nullable=True),
        _check("position BETWEEN 1 AND 20", "resources_position_in_range"),
        _check("kind IN ('video', 'article', 'book', 'project')", "resources_kind_known"),
        _check("kind = 'project' OR url IS NOT NULL", "resources_url_unless_project"),
        *_not_blank("resources", "title_ar", "title_en"),
        _fk("level_id", "topic_levels.id", "resources"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resources")),
        sa.UniqueConstraint("level_id", "position", name=op.f("uq_resources_level_id_position")),
    )
    op.create_index(op.f("ix_resources_level_id"), "resources", ["level_id"])
    _text_child("resource_steps", "resource_id", "resources", 10)
    op.create_table(
        "resource_links",
        sa.Column("resource_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("label_ar", sa.String(length=80), nullable=False),
        sa.Column("label_en", sa.String(length=80), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        _check("position BETWEEN 1 AND 5", "resource_links_position_in_range"),
        *_not_blank("resource_links", "label_ar", "label_en"),
        _fk("resource_id", "resources.id", "resource_links"),
        sa.PrimaryKeyConstraint("resource_id", "position", name=op.f("pk_resource_links")),
    )


def downgrade() -> None:
    op.drop_table("resource_links")
    op.drop_table("resource_steps")
    op.drop_index(op.f("ix_resources_level_id"), table_name="resources")
    op.drop_table("resources")
    op.drop_table("level_checklist_items")
    op.drop_table("level_outcomes")
    op.drop_table("topic_levels")
