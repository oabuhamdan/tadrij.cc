"""ai-paths-full: token scopes, `ai_created_path`, the widened call audit (ADR 0018).

`ai_token.scope` becomes `scopes varchar(32)[]` (every old token gets `{paths:create}`, so it
keeps exactly the power it had). `ai_created_path` records which paths a model created, filled
from the audit rows of item 28. `ai_path_call` accepts every tool and outcome and gains the
status before and after and a target. Downgrade restores the single scope and drops audit rows
the old checks cannot hold; a token that held no create scope is revoked rather than widened.

Revision ID: 202612081930_ai_paths_full
Revises: 202612051000_ai_paths
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "202612081930_ai_paths_full"
down_revision: str | None = "202612051000_ai_paths"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCOPES = ("paths:create", "paths:edit", "paths:publish", "paths:all")
OLD_TOOLS = ("list_fields", "create_path")
OLD_OUTCOMES = ("created", "listed", "rejected", "disabled")
TOOLS = (
    "list_fields",
    "list_owners",
    "list_paths",
    "get_path",
    "create_path",
    "update_path",
    "set_path_links",
    "create_topic",
    "update_topic",
    "delete_topic",
    "put_level",
    "delete_level",
    "put_position",
    "create_resource",
    "replace_resource",
    "delete_resource",
    "set_path_status",
)
OUTCOMES = ("created", "listed", "changed", "rejected", "denied", "disabled")
STATUSES = ("draft", "coming_soon", "live")


def _one_of(column: str, values: Sequence[str]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def _replace_call_check(name: str, column: str, values: Sequence[str]) -> None:
    op.drop_constraint(op.f(f"ck_ai_path_call_{name}"), "ai_path_call", type_="check")
    op.create_check_constraint(
        op.f(f"ck_ai_path_call_{name}"), "ai_path_call", _one_of(column, values)
    )


def upgrade() -> None:
    _upgrade_tokens()
    _create_created_path()
    _widen_calls()


def _upgrade_tokens() -> None:
    op.add_column(
        "ai_token",
        sa.Column(
            "scopes",
            sa.ARRAY(sa.String(length=32)),
            nullable=False,
            server_default=sa.text("ARRAY['paths:create']::varchar(32)[]"),
        ),
    )
    op.alter_column("ai_token", "scopes", server_default=None)
    op.drop_constraint(op.f("ck_ai_token_scope_known"), "ai_token", type_="check")
    op.drop_column("ai_token", "scope")
    known = ", ".join(repr(s) for s in SCOPES)
    op.create_check_constraint(
        op.f("ck_ai_token_scopes_count"), "ai_token", "cardinality(scopes) BETWEEN 1 AND 4"
    )
    op.create_check_constraint(
        op.f("ck_ai_token_scopes_known"), "ai_token", f"scopes <@ ARRAY[{known}]::varchar[]"
    )
    op.create_check_constraint(
        op.f("ck_ai_token_all_needs_edit_or_publish"),
        "ai_token",
        "NOT ('paths:all' = ANY(scopes)) OR scopes && ARRAY['paths:edit','paths:publish']"
        "::varchar[]",
    )


def _create_created_path() -> None:
    op.create_table(
        "ai_created_path",
        sa.Column("path_id", sa.Integer(), nullable=False),
        sa.Column("token_id", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["path_id"],
            ["paths.id"],
            name=op.f("fk_ai_created_path_path_id_paths"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["token_id"],
            ["ai_token.id"],
            name=op.f("fk_ai_created_path_token_id_ai_token"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("path_id", name=op.f("pk_ai_created_path")),
    )
    op.create_index("ix_ai_created_path_token_id", "ai_created_path", ["token_id"])
    # Item 28's paths: the audit kept who created each one.
    op.execute(
        "INSERT INTO ai_created_path (path_id, token_id, created_at) "
        "SELECT path_id, token_id, created_at FROM ai_path_call "
        "WHERE tool = 'create_path' AND outcome = 'created' AND path_id IS NOT NULL "
        "ON CONFLICT (path_id) DO NOTHING"
    )


def _widen_calls() -> None:
    _replace_call_check("tool_known", "tool", TOOLS)
    _replace_call_check("outcome_known", "outcome", OUTCOMES)
    op.add_column("ai_path_call", sa.Column("status_before", sa.String(length=16), nullable=True))
    op.add_column("ai_path_call", sa.Column("status_after", sa.String(length=16), nullable=True))
    op.add_column("ai_path_call", sa.Column("target", sa.String(length=120), nullable=True))
    for column in ("status_before", "status_after"):
        op.create_check_constraint(
            op.f(f"ck_ai_path_call_{column}_known"),
            "ai_path_call",
            f"{column} IS NULL OR {_one_of(column, STATUSES)}",
        )


def downgrade() -> None:
    for column in ("status_before", "status_after"):
        op.drop_constraint(op.f(f"ck_ai_path_call_{column}_known"), "ai_path_call", type_="check")
    op.drop_column("ai_path_call", "target")
    op.drop_column("ai_path_call", "status_after")
    op.drop_column("ai_path_call", "status_before")
    op.execute(
        "DELETE FROM ai_path_call WHERE tool NOT IN ('list_fields', 'create_path') "
        "OR outcome NOT IN ('created', 'listed', 'rejected', 'disabled')"
    )
    _replace_call_check("tool_known", "tool", OLD_TOOLS)
    _replace_call_check("outcome_known", "outcome", OLD_OUTCOMES)
    op.drop_index("ix_ai_created_path_token_id", table_name="ai_created_path")
    op.drop_table("ai_created_path")
    _downgrade_tokens()


def _downgrade_tokens() -> None:
    # A token without the create scope has nothing to keep in a create-only world: revoke it.
    op.execute(
        "UPDATE ai_token SET revoked_at = now() "
        "WHERE revoked_at IS NULL AND NOT ('paths:create' = ANY(scopes))"
    )
    op.drop_constraint(op.f("ck_ai_token_all_needs_edit_or_publish"), "ai_token", type_="check")
    op.drop_constraint(op.f("ck_ai_token_scopes_known"), "ai_token", type_="check")
    op.drop_constraint(op.f("ck_ai_token_scopes_count"), "ai_token", type_="check")
    op.add_column(
        "ai_token",
        sa.Column("scope", sa.String(length=32), nullable=False, server_default="paths:create"),
    )
    op.alter_column("ai_token", "scope", server_default=None)
    op.create_check_constraint(
        op.f("ck_ai_token_scope_known"), "ai_token", "scope IN ('paths:create')"
    )
    op.drop_column("ai_token", "scopes")
