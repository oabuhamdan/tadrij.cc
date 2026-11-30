"""any-field: an onboarding goal is a path, not one of five fixed goals.

Revision ID: 202612011300_goal_path
Revises: 202612011200_covers
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612011300_goal_path"
down_revision: str | None = "202612011200_covers"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

GOALS = "'web', 'data', 'mobile', 'ui', 'cloud', 'unsure'"
# old goal -> slug of the sample path it becomes; ui, cloud and unsure had no path
GOAL_SLUGS = {"web": "web-development", "data": "data-analysis", "mobile": "mobile-development"}
BACKUP = "onboarding_goal_backup"  # nothing in the app reads it; `downgrade` does and drops it


def upgrade() -> None:
    op.create_table(
        BACKUP,
        sa.Column("account_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("goal", sa.String(length=16), nullable=False),
        sa.PrimaryKeyConstraint("account_id", name=f"pk_{BACKUP}"),
    )
    op.execute(
        f"INSERT INTO {BACKUP} (account_id, goal)"  # noqa: S608  (constant name)
        " SELECT account_id, goal FROM onboarding_answer WHERE goal IS NOT NULL"
    )
    op.add_column("onboarding_answer", sa.Column("goal_path_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        op.f("fk_onboarding_answer_goal_path_id_paths"),
        "onboarding_answer",
        "paths",
        ["goal_path_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_onboarding_answer_goal_path_id"), "onboarding_answer", ["goal_path_id"]
    )
    for goal, slug in GOAL_SLUGS.items():
        op.execute(
            sa.text(
                "UPDATE onboarding_answer SET goal_path_id = (SELECT id FROM paths WHERE slug = :slug)"
                " WHERE goal = :goal"
            ).bindparams(slug=slug, goal=goal)
        )
    op.drop_constraint("goal_known", "onboarding_answer", type_="check")
    op.drop_column("onboarding_answer", "goal")


def downgrade() -> None:
    op.add_column("onboarding_answer", sa.Column("goal", sa.String(length=16), nullable=True))
    # Answers untouched since the upgrade get their exact original goal back (ui and cloud too);
    # one saved again since then (its path differs from the backfilled one) is mapped below.
    op.execute(
        f"UPDATE onboarding_answer a SET goal = b.goal FROM {BACKUP} b"  # noqa: S608
        " WHERE b.account_id = a.account_id AND a.goal_path_id IS NOT DISTINCT FROM"
        " (SELECT id FROM paths WHERE slug = CASE b.goal WHEN 'web' THEN 'web-development'"
        " WHEN 'data' THEN 'data-analysis' WHEN 'mobile' THEN 'mobile-development' END)"
    )
    # Answers saved after it: a sample path maps back to its goal, any other path is `unsure`.
    for goal, slug in GOAL_SLUGS.items():
        op.execute(
            sa.text(
                "UPDATE onboarding_answer SET goal = :goal WHERE goal IS NULL AND goal_path_id ="
                " (SELECT id FROM paths WHERE slug = :slug)"
            ).bindparams(slug=slug, goal=goal)
        )
    op.execute(
        "UPDATE onboarding_answer SET goal = 'unsure'"
        " WHERE goal IS NULL AND goal_path_id IS NOT NULL"
    )
    op.drop_table(BACKUP)
    op.create_check_constraint(
        "goal_known", "onboarding_answer", f"goal IS NULL OR goal IN ({GOALS})"
    )
    op.drop_index(op.f("ix_onboarding_answer_goal_path_id"), table_name="onboarding_answer")
    op.drop_constraint(
        op.f("fk_onboarding_answer_goal_path_id_paths"), "onboarding_answer", type_="foreignkey"
    )
    op.drop_column("onboarding_answer", "goal_path_id")
