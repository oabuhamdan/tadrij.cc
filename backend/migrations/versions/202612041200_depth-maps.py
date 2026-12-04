"""depth-maps: `topics.from_depth` and per-depth node positions.

Revision ID: 202612041200_depth_maps
Revises: 202612031000_site_sections
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612041200_depth_maps"
down_revision: str | None = "202612031000_site_sections"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MAX_COORDINATE = 2000


def upgrade() -> None:
    op.add_column(
        "topics", sa.Column("from_depth", sa.SmallInteger(), server_default="1", nullable=False)
    )
    op.create_check_constraint(
        op.f("ck_topics_from_depth_in_range"), "topics", "from_depth BETWEEN 1 AND 3"
    )
    op.create_check_constraint(
        op.f("ck_topics_from_depth_topics_only"), "topics", "kind = 'topic' OR from_depth = 1"
    )
    op.create_table(
        "topic_depth_positions",
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("depth", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("map_x", sa.SmallInteger(), nullable=False),
        sa.Column("map_y", sa.SmallInteger(), nullable=False),
        sa.CheckConstraint(
            "depth BETWEEN 1 AND 3", name=op.f("ck_topic_depth_positions_depth_in_range")
        ),
        sa.CheckConstraint(
            f"map_x BETWEEN 0 AND {MAX_COORDINATE}",
            name=op.f("ck_topic_depth_positions_map_x_in_range"),
        ),
        sa.CheckConstraint(
            f"map_y BETWEEN 0 AND {MAX_COORDINATE}",
            name=op.f("ck_topic_depth_positions_map_y_in_range"),
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name=op.f("fk_topic_depth_positions_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("topic_id", "depth", name=op.f("pk_topic_depth_positions")),
    )


def downgrade() -> None:
    op.drop_table("topic_depth_positions")
    op.drop_constraint(op.f("ck_topics_from_depth_topics_only"), "topics", type_="check")
    op.drop_constraint(op.f("ck_topics_from_depth_in_range"), "topics", type_="check")
    op.drop_column("topics", "from_depth")
