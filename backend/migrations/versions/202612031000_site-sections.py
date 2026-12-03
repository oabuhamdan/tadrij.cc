"""site-sections: the `site_section` table with the seven public sections (ADR 0015).

Revision ID: 202612031000_site_sections
Revises: 202612021200_progress_share
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612031000_site_sections"
down_revision: str | None = "202612021200_progress_share"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KEYS = "'roadmaps','courses','live','calendar','trainers','contact','community'"


def upgrade() -> None:
    op.create_table(
        "site_section",
        sa.Column("key", sa.String(length=16), nullable=False),
        sa.Column("visible", sa.Boolean(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by_account_id", sa.BigInteger(), nullable=True),
        sa.CheckConstraint(f"key IN ({KEYS})", name=op.f("ck_site_section_key_known")),
        sa.CheckConstraint(
            "key <> 'roadmaps' OR visible", name=op.f("ck_site_section_roadmaps_visible")
        ),
        sa.CheckConstraint(
            "position BETWEEN 1 AND 20", name=op.f("ck_site_section_position_range")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_account_id"],
            ["account.id"],
            name=op.f("fk_site_section_updated_by_account_id_account"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_site_section")),
    )
    op.create_index(
        "ix_site_section_updated_by_account_id", "site_section", ["updated_by_account_id"]
    )
    # Production runs migrations, not seeds: Courses and Live sessions start hidden.
    op.execute(
        """
        INSERT INTO site_section (key, visible, position, updated_at) VALUES
            ('roadmaps', true, 1, now()), ('courses', false, 2, now()),
            ('live', false, 3, now()), ('calendar', true, 4, now()),
            ('trainers', true, 5, now()), ('contact', true, 6, now()),
            ('community', true, 7, now())
        ON CONFLICT (key) DO NOTHING
        """
    )


def downgrade() -> None:
    op.drop_index("ix_site_section_updated_by_account_id", table_name="site_section")
    op.drop_table("site_section")
