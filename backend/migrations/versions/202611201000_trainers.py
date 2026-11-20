"""trainers: role, specialty, bio and display order; expertise tags and social links.

Revision ID: 202611201000_trainers
Revises: 202611192012_auth_roles
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611201000_trainers"
down_revision: str | None = "202611192012_auth_roles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SPECIALTIES = "'frontend', 'backend', 'data', 'devops'"
LINK_KINDS = "'linkedin', 'github', 'x', 'youtube', 'website'"


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def upgrade() -> None:
    op.add_column("trainers", sa.Column("role_ar", sa.String(length=80), nullable=True))
    op.add_column("trainers", sa.Column("role_en", sa.String(length=80), nullable=True))
    op.add_column("trainers", sa.Column("specialty", sa.String(length=16), nullable=True))
    op.add_column("trainers", sa.Column("years_experience", sa.SmallInteger(), nullable=True))
    op.add_column("trainers", sa.Column("bio_ar", sa.String(length=1200), nullable=True))
    op.add_column("trainers", sa.Column("bio_en", sa.String(length=1200), nullable=True))
    op.add_column(
        "trainers",
        sa.Column("display_order", sa.SmallInteger(), server_default="0", nullable=False),
    )
    op.execute("UPDATE trainers SET role_ar = 'مدرّب', role_en = 'Trainer', specialty = 'frontend'")
    op.alter_column("trainers", "role_ar", nullable=False)
    op.alter_column("trainers", "role_en", nullable=False)
    op.alter_column("trainers", "specialty", nullable=False)
    op.create_check_constraint(
        op.f("ck_trainers_role_ar_not_blank"), "trainers", "length(trim(role_ar)) >= 1"
    )
    op.create_check_constraint(
        op.f("ck_trainers_role_en_not_blank"), "trainers", "length(trim(role_en)) >= 1"
    )
    op.create_check_constraint(
        op.f("ck_trainers_specialty_known"), "trainers", f"specialty IN ({SPECIALTIES})"
    )
    op.create_check_constraint(
        op.f("ck_trainers_years_experience_range"),
        "trainers",
        "years_experience IS NULL OR (years_experience >= 0 AND years_experience <= 60)",
    )
    op.create_check_constraint(
        op.f("ck_trainers_bio_both_or_none"),
        "trainers",
        "(bio_ar IS NULL AND bio_en IS NULL)"
        " OR (bio_ar IS NOT NULL AND bio_en IS NOT NULL"
        " AND length(trim(bio_ar)) >= 1 AND length(trim(bio_en)) >= 1)",
    )
    op.create_index("ix_trainers_display_order_slug", "trainers", ["display_order", "slug"])

    op.create_table(
        "trainer_expertise",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("trainer_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("label_ar", sa.String(length=40), nullable=False),
        sa.Column("label_en", sa.String(length=40), nullable=False),
        _check("position >= 1 AND position <= 10", "trainer_expertise_position_range"),
        _check("length(trim(label_ar)) >= 1", "trainer_expertise_label_ar_not_blank"),
        _check("length(trim(label_en)) >= 1", "trainer_expertise_label_en_not_blank"),
        sa.ForeignKeyConstraint(
            ["trainer_id"],
            ["trainers.id"],
            name=op.f("fk_trainer_expertise_trainer_id_trainers"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trainer_expertise")),
        sa.UniqueConstraint(
            "trainer_id", "position", name=op.f("uq_trainer_expertise_trainer_id_position")
        ),
    )
    op.create_table(
        "trainer_links",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("trainer_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        _check(f"kind IN ({LINK_KINDS})", "trainer_links_kind_known"),
        _check("url LIKE 'https://%'", "trainer_links_url_is_https"),
        sa.ForeignKeyConstraint(
            ["trainer_id"],
            ["trainers.id"],
            name=op.f("fk_trainer_links_trainer_id_trainers"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trainer_links")),
        sa.UniqueConstraint("trainer_id", "kind", name=op.f("uq_trainer_links_trainer_id_kind")),
    )


def downgrade() -> None:
    op.drop_table("trainer_links")
    op.drop_table("trainer_expertise")
    op.drop_index("ix_trainers_display_order_slug", table_name="trainers")
    for name in (
        "bio_both_or_none",
        "years_experience_range",
        "specialty_known",
        "role_en_not_blank",
        "role_ar_not_blank",
    ):
        op.drop_constraint(op.f(f"ck_trainers_{name}"), "trainers", type_="check")
    for column in (
        "display_order",
        "bio_en",
        "bio_ar",
        "years_experience",
        "specialty",
        "role_en",
        "role_ar",
    ):
        op.drop_column("trainers", column)
