"""path-editor: when an owner last published, and a deferrable topic order constraint.

Revision ID: 202611281000_path_editor
Revises: 202611261211_my_roadmap
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611281000_path_editor"
down_revision: str | None = "202611201300_contributions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STEP_CONSTRAINT = "uq_topics_path_id_step_step_position"
COLUMNS = ["path_id", "step", "step_position"]


def upgrade() -> None:
    op.add_column(
        "path_profile", sa.Column("published_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.drop_constraint(STEP_CONSTRAINT, "topics", type_="unique")
    op.create_unique_constraint(
        STEP_CONSTRAINT, "topics", COLUMNS, deferrable=True, initially="IMMEDIATE"
    )


def downgrade() -> None:
    op.drop_constraint(STEP_CONSTRAINT, "topics", type_="unique")
    op.create_unique_constraint(STEP_CONSTRAINT, "topics", COLUMNS)
    op.drop_column("path_profile", "published_at")
