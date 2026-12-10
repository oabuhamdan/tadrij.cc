"""resource-language: record the language of every linked resource ("Missing in Arabic").

Revision ID: 202612111200_resource_language
Revises: 202612101900_ai_full_control
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612111200_resource_language"
down_revision: str | None = "202612101900_ai_full_control"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add `language` (default `ar`); today's linked material is nearly all English, so every
    non-project row with a url becomes `en` and the content team re-labels the rest."""
    op.add_column(
        "resources",
        sa.Column("language", sa.String(2), nullable=False, server_default="ar"),
    )
    op.execute("UPDATE resources SET language = 'en' WHERE kind <> 'project' AND url IS NOT NULL")
    op.create_check_constraint(
        "ck_resources_language_known", "resources", "language IN ('ar', 'en')"
    )
    op.create_check_constraint(
        "ck_resources_project_is_arabic", "resources", "kind <> 'project' OR language = 'ar'"
    )
    op.create_index(
        "ix_resources_english",
        "resources",
        ["level_id"],
        postgresql_where=sa.text("language = 'en'"),
    )


def downgrade() -> None:
    """Drop the column with its constraints and index."""
    op.drop_index("ix_resources_english", table_name="resources")
    op.drop_constraint("ck_resources_project_is_arabic", "resources", type_="check")
    op.drop_constraint("ck_resources_language_known", "resources", type_="check")
    op.drop_column("resources", "language")
