"""courses: courses, lessons, topic links, tracking and finished lessons (item `courses`).

Revision ID: 202611201200_courses
Revises: 202611192012_auth_roles
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202611201200_courses"
down_revision: str | None = "202611192012_auth_roles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SLUG = "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'"
COVERS = "'web', 'js', 'git', 'react', 'node', 'sql', 'python', 'bi', 'mobile', 'deploy'"


def _check(sql: str, name: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(sql, name=op.f(f"ck_{name}"))


def _not_blank(table: str, column: str) -> sa.CheckConstraint:
    return _check(f"length(trim({column})) >= 1", f"{table}_{column}_not_blank")


def upgrade() -> None:
    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("title_ar", sa.String(length=120), nullable=False),
        sa.Column("title_en", sa.String(length=120), nullable=False),
        sa.Column("summary_ar", sa.String(length=240), nullable=False),
        sa.Column("summary_en", sa.String(length=240), nullable=False),
        sa.Column("about_ar", sa.String(length=2000), nullable=False),
        sa.Column("about_en", sa.String(length=2000), nullable=False),
        sa.Column("trainer_id", sa.Integer(), nullable=False),
        sa.Column("cover_kind", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="draft", nullable=False),
        sa.Column("display_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        _check(SLUG, "courses_slug_format"),
        _not_blank("courses", "title_ar"),
        _not_blank("courses", "title_en"),
        _not_blank("courses", "summary_ar"),
        _not_blank("courses", "summary_en"),
        _not_blank("courses", "about_ar"),
        _not_blank("courses", "about_en"),
        _check(f"cover_kind IN ({COVERS})", "courses_cover_kind_known"),
        _check("status IN ('draft', 'in_review', 'published')", "courses_status_known"),
        sa.ForeignKeyConstraint(
            ["trainer_id"],
            ["trainers.id"],
            name=op.f("fk_courses_trainer_id_trainers"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_courses")),
        sa.UniqueConstraint("slug", name=op.f("uq_courses_slug")),
    )
    op.create_index(op.f("ix_courses_trainer_id"), "courses", ["trainer_id"])
    op.create_index(
        "ix_courses_status_display_order_slug", "courses", ["status", "display_order", "slug"]
    )

    op.create_table(
        "lessons",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("title_ar", sa.String(length=120), nullable=False),
        sa.Column("title_en", sa.String(length=120), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("video_url", sa.String(length=2048), nullable=True),
        _check("position BETWEEN 1 AND 500", "lessons_position_in_range"),
        _not_blank("lessons", "title_ar"),
        _not_blank("lessons", "title_en"),
        _check("duration_seconds BETWEEN 1 AND 43200", "lessons_duration_in_range"),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_lessons_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lessons")),
        sa.UniqueConstraint("course_id", "position", name=op.f("uq_lessons_course_id_position")),
    )

    op.create_table(
        "course_topics",
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("level", sa.String(length=16), nullable=False),
        _check("level IN ('essentials', 'practitioner', 'mastery')", "course_topics_level_known"),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_course_topics_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["topics.id"],
            name=op.f("fk_course_topics_topic_id_topics"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("course_id", "topic_id", "level", name=op.f("pk_course_topics")),
    )
    op.create_index(op.f("ix_course_topics_topic_id"), "course_topics", ["topic_id"])

    op.create_table(
        "course_enrollments",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("tracked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_course_enrollments_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_course_enrollments_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("account_id", "course_id", name=op.f("pk_course_enrollments")),
    )
    op.create_index(op.f("ix_course_enrollments_course_id"), "course_enrollments", ["course_id"])

    op.create_table(
        "lesson_completions",
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["account.id"],
            name=op.f("fk_lesson_completions_account_id_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_lesson_completions_lesson_id_lessons"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("account_id", "lesson_id", name=op.f("pk_lesson_completions")),
    )
    op.create_index(op.f("ix_lesson_completions_lesson_id"), "lesson_completions", ["lesson_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_lesson_completions_lesson_id"), table_name="lesson_completions")
    op.drop_table("lesson_completions")
    op.drop_index(op.f("ix_course_enrollments_course_id"), table_name="course_enrollments")
    op.drop_table("course_enrollments")
    op.drop_index(op.f("ix_course_topics_topic_id"), table_name="course_topics")
    op.drop_table("course_topics")
    op.drop_table("lessons")
    op.drop_index("ix_courses_status_display_order_slug", table_name="courses")
    op.drop_index(op.f("ix_courses_trainer_id"), table_name="courses")
    op.drop_table("courses")
