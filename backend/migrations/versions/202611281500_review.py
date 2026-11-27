"""review: a snooze end date on contributions and an index for the owner's queue.

Revision ID: 202611281500_review
Revises: 202611281000_path_editor
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611281500_review"
down_revision: str | None = "202611281000_path_editor"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CHECK = "ck_contributions_snoozed_has_until"
INDEX = "ix_contributions_topic_id_status"


def upgrade() -> None:
    op.add_column(
        "contributions", sa.Column("snoozed_until", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_check_constraint(
        CHECK, "contributions", "status <> 'snoozed' OR snoozed_until IS NOT NULL"
    )
    op.create_index(INDEX, "contributions", ["topic_id", "status"])


def downgrade() -> None:
    op.drop_index(INDEX, table_name="contributions")
    op.drop_constraint(CHECK, "contributions", type_="check")
    op.drop_column("contributions", "snoozed_until")
