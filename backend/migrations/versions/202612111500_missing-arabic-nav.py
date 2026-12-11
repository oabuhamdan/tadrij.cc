"""missing-arabic-nav: "Missing in Arabic" becomes a public section an admin can switch.

Revision ID: 202612111500_missing_arabic_nav
Revises: 202612111200_resource_language
"""

from collections.abc import Sequence

from alembic import op

revision: str = "202612111500_missing_arabic_nav"
down_revision: str | None = "202612111200_resource_language"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_KEYS = "'roadmaps','courses','live','calendar','trainers','contact','community'"
NEW_KEYS = f"{OLD_KEYS},'missing-arabic'"
CHECK = "key_known"


def upgrade() -> None:
    """Allow the eighth key and add its row (visible, last in the menu)."""
    op.drop_constraint(op.f("ck_site_section_key_known"), "site_section", type_="check")
    op.create_check_constraint(CHECK, "site_section", f"key IN ({NEW_KEYS})")
    op.execute(
        """
        INSERT INTO site_section (key, visible, position, updated_at)
        VALUES ('missing-arabic', true, 8, now())
        ON CONFLICT (key) DO NOTHING
        """
    )


def downgrade() -> None:
    """Remove the row and go back to the seven keys."""
    op.execute("DELETE FROM site_section WHERE key = 'missing-arabic'")
    op.drop_constraint(op.f("ck_site_section_key_known"), "site_section", type_="check")
    op.create_check_constraint(CHECK, "site_section", f"key IN ({OLD_KEYS})")
