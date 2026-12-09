"""Tables of AI path creation (ADR 0017): the switch, the admin-issued tokens and the call audit."""

from datetime import datetime
from typing import Literal, get_args

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AiPathSetting(Base):
    """The single row (id 1) saying whether an AI model may create paths; off by default."""

    __tablename__ = "ai_path_setting"
    __table_args__ = (
        CheckConstraint("id = 1", name="single_row"),
        Index("ix_ai_path_setting_updated_by_account_id", "updated_by_account_id"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_by_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL"), nullable=True
    )


# ADR 0018: what a token may do. `paths:all` only widens reach and needs edit or publish.
Scope = Literal["paths:create", "paths:edit", "paths:publish", "paths:all"]
TOKEN_SCOPES: tuple[str, ...] = get_args(Scope)
# Kept in step with `audit.Tool` and `audit.Outcome` (a test compares them with the database).
CALL_TOOLS = (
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
CALL_OUTCOMES = ("created", "listed", "changed", "rejected", "denied", "disabled")
PATH_STATUSES = ("draft", "coming_soon", "live")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class AiToken(Base):
    """A scoped credential an admin gave to one model; only its SHA-256 is stored (ADR 0017)."""

    __tablename__ = "ai_token"
    __table_args__ = (
        CheckConstraint("length(trim(label)) >= 1", name="label_not_blank"),
        CheckConstraint("cardinality(scopes) BETWEEN 1 AND 4", name="scopes_count"),
        CheckConstraint(
            f"scopes <@ ARRAY[{', '.join(repr(s) for s in TOKEN_SCOPES)}]::varchar[]",
            name="scopes_known",
        ),
        CheckConstraint(
            "NOT ('paths:all' = ANY(scopes)) OR scopes && ARRAY['paths:edit','paths:publish']"
            "::varchar[]",
            name="all_needs_edit_or_publish",
        ),
        CheckConstraint("expires_at > created_at", name="expires_after_created"),
        Index("ix_ai_token_admin_account_id", "admin_account_id"),
        Index("ix_ai_token_revoked_by_account_id", "revoked_by_account_id"),
        Index("ix_ai_token_created_at_id", "created_at", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    admin_account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    token_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False, unique=True)
    token_prefix: Mapped[str] = mapped_column(String(12), nullable=False)
    scopes: Mapped[list[str]] = mapped_column(ARRAY(String(32)), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_by_account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL")
    )


class AiPathCall(Base):
    """One audited model call: ids and outcome only, no prompt, model name or address."""

    __tablename__ = "ai_path_call"
    __table_args__ = (
        CheckConstraint(_one_of("tool", CALL_TOOLS), name="tool_known"),
        CheckConstraint(_one_of("outcome", CALL_OUTCOMES), name="outcome_known"),
        CheckConstraint(
            f"status_before IS NULL OR {_one_of('status_before', PATH_STATUSES)}",
            name="status_before_known",
        ),
        CheckConstraint(
            f"status_after IS NULL OR {_one_of('status_after', PATH_STATUSES)}",
            name="status_after_known",
        ),
        Index("ix_ai_path_call_created_at_id", "created_at", "id"),
        Index("ix_ai_path_call_token_id", "token_id"),
        Index("ix_ai_path_call_path_id", "path_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    token_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("ai_token.id", ondelete="SET NULL")
    )
    path_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("paths.id", ondelete="SET NULL")
    )
    tool: Mapped[str] = mapped_column(String(32), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status_before: Mapped[str | None] = mapped_column(String(16))
    status_after: Mapped[str | None] = mapped_column(String(16))
    target: Mapped[str | None] = mapped_column(String(120))


class AiCreatedPathRecord(Base):
    """A path a model created (ADR 0018): the reach of a token without `paths:all`."""

    __tablename__ = "ai_created_path"
    __table_args__ = (Index("ix_ai_created_path_token_id", "token_id"),)

    path_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("paths.id", ondelete="CASCADE"), primary_key=True
    )
    token_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("ai_token.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
