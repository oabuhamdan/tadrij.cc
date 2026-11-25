"""live: live sessions, their prep items and student registrations.

Revision ID: 202611201500_live
Revises: 202611201100_roadmap_map_topic
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611201500_live"
down_revision: str | None = "202611201100_roadmap_map_topic"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SLUG = "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'"


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def upgrade() -> None:
    op.create_table(
        "live_sessions",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("title_ar", sa.String(length=120), nullable=False),
        sa.Column("title_en", sa.String(length=120), nullable=False),
        sa.Column("description_ar", sa.String(length=600), nullable=True),
        sa.Column("description_en", sa.String(length=600), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_minutes", sa.SmallInteger(), nullable=False),
        sa.Column("platform", sa.String(length=8), nullable=False),
        sa.Column("join_url", sa.String(length=2048), nullable=False),
        sa.Column("trainer_id", sa.Integer(), nullable=False),
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=True),
        sa.Column("level", sa.String(length=12), nullable=True),
        sa.Column("recording_url", sa.String(length=2048), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        _check(SLUG, "live_sessions_slug_format"),
        _check("length(trim(title_ar)) >= 1", "live_sessions_title_ar_not_blank"),
        _check("length(trim(title_en)) >= 1", "live_sessions_title_en_not_blank"),
        _check(
            "(description_ar IS NULL AND description_en IS NULL)"
            " OR (description_ar IS NOT NULL AND description_en IS NOT NULL"
            " AND length(trim(description_ar)) >= 1 AND length(trim(description_en)) >= 1)",
            "live_sessions_description_both_or_none",
        ),
        _check("duration_minutes BETWEEN 5 AND 480", "live_sessions_duration_range"),
        _check("platform IN ('zoom', 'teams')", "live_sessions_platform_known"),
        _check("join_url LIKE 'https://%'", "live_sessions_join_url_is_https"),
        _check(
            "level IS NULL OR level IN ('essentials', 'practitioner', 'mastery')",
            "live_sessions_level_known",
        ),
        _check("level IS NULL OR topic_id IS NOT NULL", "live_sessions_level_needs_topic"),
        _check(
            "recording_url IS NULL OR recording_url LIKE 'https://%'",
            "live_sessions_recording_is_https",
        ),
        sa.ForeignKeyConstraint(
            ["trainer_id"],
            ["trainers.id"],
            name=op.f("fk_live_sessions_trainer_id_trainers"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["path_id"],
            ["paths.id"],
            name=op.f("fk_live_sessions_path_id_paths"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name=op.f("fk_live_sessions_topic_id_topics"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_live_sessions")),
        sa.UniqueConstraint("slug", name=op.f("uq_live_sessions_slug")),
    )
    op.create_index("ix_live_sessions_starts_at", "live_sessions", ["starts_at"])
    op.create_index("ix_live_sessions_path_id_starts_at", "live_sessions", ["path_id", "starts_at"])
    op.create_index(
        "ix_live_sessions_trainer_id_starts_at", "live_sessions", ["trainer_id", "starts_at"]
    )

    op.create_table(
        "live_session_prep_items",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("text_ar", sa.String(length=200), nullable=False),
        sa.Column("text_en", sa.String(length=200), nullable=False),
        _check("position BETWEEN 1 AND 10", "live_session_prep_items_position_range"),
        _check("length(trim(text_ar)) >= 1", "live_session_prep_items_text_ar_not_blank"),
        _check("length(trim(text_en)) >= 1", "live_session_prep_items_text_en_not_blank"),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["live_sessions.id"],
            name=op.f("fk_live_session_prep_items_session_id_live_sessions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_live_session_prep_items")),
        sa.UniqueConstraint(
            "session_id", "position", name=op.f("uq_live_session_prep_items_session_id_position")
        ),
    )

    op.create_table(
        "live_registrations",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["live_sessions.id"],
            name=op.f("fk_live_registrations_session_id_live_sessions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_live_registrations_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_live_registrations")),
        sa.UniqueConstraint(
            "session_id", "account_id", name=op.f("uq_live_registrations_session_id_account_id")
        ),
    )
    op.create_index(
        "ix_live_registrations_account_id_created_at",
        "live_registrations",
        ["account_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_live_registrations_account_id_created_at", table_name="live_registrations")
    op.drop_table("live_registrations")
    op.drop_table("live_session_prep_items")
    op.drop_index("ix_live_sessions_trainer_id_starts_at", table_name="live_sessions")
    op.drop_index("ix_live_sessions_path_id_starts_at", table_name="live_sessions")
    op.drop_index("ix_live_sessions_starts_at", table_name="live_sessions")
    op.drop_table("live_sessions")
