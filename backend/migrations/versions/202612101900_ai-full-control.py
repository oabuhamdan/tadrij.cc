"""ai-full-control: every existing AI token gets every scope (no limits on the AI).

Revision ID: 202612101900_ai_full_control
Revises: 202612081930_ai_paths_full
"""

from collections.abc import Sequence

from alembic import op

revision: str = "202612101900_ai_full_control"
down_revision: str | None = "202612081930_ai_paths_full"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Widen every token to create, edit, publish and all; the scope data stays selectable."""
    op.execute(
        "UPDATE ai_token SET scopes = ARRAY['paths:create','paths:edit','paths:publish','paths:all']"
        "::varchar[]"
    )


def downgrade() -> None:
    """The earlier scopes are not recoverable; tokens keep the wide set."""
