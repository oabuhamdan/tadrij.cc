"""Tables of AI path creation (ADR 0017): the switch, the admin-issued tokens and the call audit."""

from datetime import datetime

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


TOKEN_SCOPES = ("paths:create",)
CALL_TOOLS = ("list_fields", "create_path")
CALL_OUTCOMES = ("created", "listed", "rejected", "disabled")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class AiToken(Base):
    """A scoped credential an admin gave to one model; only its SHA-256 is stored (ADR 0017)."""

    __tablename__ = "ai_token"
    __table_args__ = (
        CheckConstraint("length(trim(label)) >= 1", name="label_not_blank"),
        CheckConstraint(_one_of("scope", TOKEN_SCOPES), name="scope_known"),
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
    scope: Mapped[str] = mapped_column(String(32), nullable=False)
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
