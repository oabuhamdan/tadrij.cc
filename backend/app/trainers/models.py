"""The `trainers` table: a trainer's public profile, separate from any account (ADR 0005)."""

from datetime import datetime

from sqlalchemy import (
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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.fields.models import Field

SLUG_PATTERN = "^[a-z0-9]+(-[a-z0-9]+)*$"
LINK_KINDS = ("linkedin", "github", "x", "youtube", "website")


def _one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Trainer(Base):
    """A trainer who curates paths; item 10 (`trainers`) extends this table."""

    __tablename__ = "trainers"
    __table_args__ = (
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_format"),
        CheckConstraint("length(trim(name_ar)) >= 1", name="name_ar_not_blank"),
        CheckConstraint("length(trim(name_en)) >= 1", name="name_en_not_blank"),
        CheckConstraint(
            "portrait IS NULL OR portrait IN ('p01','p02','p03','p04','p05','p06',"
            "'p07','p08','p09','p10','p11','p12')",
            name="portrait_known",
        ),
        CheckConstraint("length(trim(role_ar)) >= 1", name="role_ar_not_blank"),
        CheckConstraint("length(trim(role_en)) >= 1", name="role_en_not_blank"),
        CheckConstraint(
            "years_experience IS NULL OR (years_experience >= 0 AND years_experience <= 60)",
            name="years_experience_range",
        ),
        CheckConstraint(
            "(bio_ar IS NULL AND bio_en IS NULL)"
            " OR (bio_ar IS NOT NULL AND bio_en IS NOT NULL"
            " AND length(trim(bio_ar)) >= 1 AND length(trim(bio_en)) >= 1)",
            name="bio_both_or_none",
        ),
        Index("ix_trainers_display_order_slug", "display_order", "slug"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name_ar: Mapped[str] = mapped_column(String(80), nullable=False)
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    portrait: Mapped[str | None] = mapped_column(String(3))
    photo: Mapped[str | None] = mapped_column(String(2048))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    role_ar: Mapped[str] = mapped_column(String(80), nullable=False)
    role_en: Mapped[str] = mapped_column(String(80), nullable=False)
    field_id: Mapped[int] = mapped_column(
        ForeignKey("fields.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    years_experience: Mapped[int | None] = mapped_column(SmallInteger)
    bio_ar: Mapped[str | None] = mapped_column(String(1200))
    bio_en: Mapped[str | None] = mapped_column(String(1200))
    display_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    # The account that runs this profile (ADR 0005, 0007); never part of a public response.
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="SET NULL"), unique=True
    )

    # False for the profile an admin gets when issuing an AI token (ADR 0017): it owns drafts but
    # is not a public trainer, so no public list, page, sitemap or card lists it.
    listed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    field: Mapped[Field] = relationship(lazy="raise")


class TrainerExpertise(Base):
    """One free-label expertise tag of a trainer, in display order (not the field filter)."""

    __tablename__ = "trainer_expertise"
    __table_args__ = (
        CheckConstraint("position >= 1 AND position <= 10", name="position_range"),
        CheckConstraint("length(trim(label_ar)) >= 1", name="label_ar_not_blank"),
        CheckConstraint("length(trim(label_en)) >= 1", name="label_en_not_blank"),
        UniqueConstraint("trainer_id", "position"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainers.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    label_ar: Mapped[str] = mapped_column(String(40), nullable=False)
    label_en: Mapped[str] = mapped_column(String(40), nullable=False)


class TrainerLink(Base):
    """A social link of a trainer: one per kind, always https."""

    __tablename__ = "trainer_links"
    __table_args__ = (
        CheckConstraint(_one_of("kind", LINK_KINDS), name="kind_known"),
        CheckConstraint("url LIKE 'https://%'", name="url_is_https"),
        UniqueConstraint("trainer_id", "kind"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainers.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
