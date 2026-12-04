"""Tables of the auth feature: `account`, `account_session` (spec feature 1 `sign-up`) and
`account_role` (feature 3 `roles`)."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.auth.schemas import Role
from app.core.db import Base


class Account(Base):
    """A person who signed up. Every account is a student (ADR 0006).

    `email` is stored trimmed and lower-cased, so one address is one account however typed.
    """

    __tablename__ = "account"
    __table_args__ = (
        UniqueConstraint("email"),
        CheckConstraint("email = lower(email)", name="email_lower_case"),
        CheckConstraint("char_length(email) BETWEEN 3 AND 254", name="email_length"),
        CheckConstraint("char_length(btrim(display_name)) >= 1", name="display_name_not_blank"),
        Index("ix_account_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Set when the person proved the inbox (verification link, password reset, Google); null
    # until then. Soft policy: an unverified account keeps full access (ADR 0016).
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Rows go with the account in the database (ON DELETE CASCADE), never loaded to delete.
    role_grants: Mapped[list["AccountRole"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def roles(self) -> frozenset[Role]:
        """The stored roles; student is never stored, every account is one (ADR 0006)."""
        return frozenset(Role(grant.role) for grant in self.role_grants)


class AccountRole(Base):
    """One stored role of an account (glossary "Role"): `trainer` or `admin`.

    Student is every account and path owner is derived from path ownership (ADR 0006), so
    neither is a row here.
    """

    __tablename__ = "account_role"
    __table_args__ = (
        CheckConstraint(
            "role IN (" + ", ".join(f"'{role.value}'" for role in Role) + ")", name="role_known"
        ),
    )

    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(16), primary_key=True, index=True)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AccountSession(Base):
    """One signed-in browser of an account (glossary "Session").

    Keyed by the SHA-256 of the cookie token; the token itself is never stored (ADR 0006).
    """

    __tablename__ = "account_session"
    __table_args__ = (CheckConstraint("expires_at > created_at", name="expires_after_created"),)

    token_hash: Mapped[str] = mapped_column(CHAR(64), primary_key=True)
    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AccountIdentity(Base):
    """A sign-in identity at an outside provider (only `google`), linked to one account.

    `(provider, subject)` is unique, so one Google person is one account (ADR 0016).
    """

    __tablename__ = "account_identity"
    __table_args__ = (
        UniqueConstraint("provider", "subject"),
        CheckConstraint("provider IN ('google')", name="provider_known"),
        CheckConstraint("char_length(subject) BETWEEN 1 AND 255", name="subject_length"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    provider: Mapped[str] = mapped_column(String(16), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    account_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
