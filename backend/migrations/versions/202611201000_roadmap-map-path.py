"""roadmap_map_path: path_profile, path_links, topic_profile, topic_links (item roadmap-map).

Revision ID: 202611201000_roadmap_map_path
Revises: 202611192012_auth_roles
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611201000_roadmap_map_path"
down_revision: str | None = "202611192012_auth_roles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def upgrade() -> None:
    op.create_table(
        "path_profile",
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("last_reviewed_on", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(
            ["path_id"],
            ["paths.id"],
            name=op.f("fk_path_profile_path_id_paths"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("path_id", name=op.f("pk_path_profile")),
    )
    op.create_table(
        "path_links",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("label_ar", sa.String(length=80), nullable=False),
        sa.Column("label_en", sa.String(length=80), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        _check("position BETWEEN 1 AND 10", "path_links_position_in_range"),
        _check(
            "kind IN ('discord', 'telegram', 'whatsapp', 'github', 'youtube', 'link')",
            "path_links_kind_known",
        ),
        _check("length(trim(label_ar)) >= 1", "path_links_label_ar_not_blank"),
        _check("length(trim(label_en)) >= 1", "path_links_label_en_not_blank"),
        sa.ForeignKeyConstraint(
            ["path_id"], ["paths.id"], name=op.f("fk_path_links_path_id_paths"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_path_links")),
        sa.UniqueConstraint("path_id", "position", name=op.f("uq_path_links_path_id_position")),
    )
    op.create_index(op.f("ix_path_links_path_id"), "path_links", ["path_id"])
    op.create_table(
        "topic_profile",
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("map_x", sa.SmallInteger(), nullable=False),
        sa.Column("map_y", sa.SmallInteger(), nullable=False),
        sa.Column("description_ar", sa.String(length=400), nullable=True),
        sa.Column("description_en", sa.String(length=400), nullable=True),
        _check("map_x BETWEEN 0 AND 2000", "topic_profile_map_x_in_range"),
        _check("map_y BETWEEN 0 AND 2000", "topic_profile_map_y_in_range"),
        _check(
            "description_ar IS NULL OR length(trim(description_ar)) >= 1",
            "topic_profile_description_ar_not_blank",
        ),
        _check(
            "description_en IS NULL OR length(trim(description_en)) >= 1",
            "topic_profile_description_en_not_blank",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name=op.f("fk_topic_profile_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("topic_id", name=op.f("pk_topic_profile")),
    )
    op.create_table(
        "topic_links",
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("after_topic_id", sa.Integer(), nullable=False),
        _check("topic_id <> after_topic_id", "topic_links_not_itself"),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name=op.f("fk_topic_links_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["after_topic_id"],
            ["topics.id"],
            name=op.f("fk_topic_links_after_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("topic_id", "after_topic_id", name=op.f("pk_topic_links")),
    )
    op.create_index("ix_topic_links_after_topic_id", "topic_links", ["after_topic_id"])


def downgrade() -> None:
    op.drop_index("ix_topic_links_after_topic_id", table_name="topic_links")
    op.drop_table("topic_links")
    op.drop_table("topic_profile")
    op.drop_index(op.f("ix_path_links_path_id"), table_name="path_links")
    op.drop_table("path_links")
    op.drop_table("path_profile")
