"""Tables that extend `paths` and `topics` for the map (one-to-one or child tables)."""

from datetime import date

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

LINK_KINDS = ("discord", "telegram", "whatsapp", "github", "youtube", "link")
MAX_COORDINATE = 2000


class PathProfile(Base):
    """What the map header adds to a path: when it was last reviewed."""

    __tablename__ = "path_profile"

    path_id: Mapped[int] = mapped_column(
        ForeignKey("paths.id", ondelete="CASCADE"), primary_key=True
    )
    last_reviewed_on: Mapped[date | None] = mapped_column(Date)


class PathLink(Base):
    """A community link of the path's owner (Discord, Telegram, ...), shown at the top."""

    __tablename__ = "path_links"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 10", name="position_in_range"),
        CheckConstraint(
            "kind IN (" + ", ".join(repr(k) for k in LINK_KINDS) + ")", name="kind_known"
        ),
        CheckConstraint("length(trim(label_ar)) >= 1", name="label_ar_not_blank"),
        CheckConstraint("length(trim(label_en)) >= 1", name="label_en_not_blank"),
        UniqueConstraint("path_id", "position"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    path_id: Mapped[int] = mapped_column(
        ForeignKey("paths.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    label_ar: Mapped[str] = mapped_column(String(80), nullable=False)
    label_en: Mapped[str] = mapped_column(String(80), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)


class TopicProfile(Base):
    """Where a node is drawn (map position) and its description; one row per node."""

    __tablename__ = "topic_profile"
    __table_args__ = (
        CheckConstraint(f"map_x BETWEEN 0 AND {MAX_COORDINATE}", name="map_x_in_range"),
        CheckConstraint(f"map_y BETWEEN 0 AND {MAX_COORDINATE}", name="map_y_in_range"),
        CheckConstraint(
            "description_ar IS NULL OR length(trim(description_ar)) >= 1",
            name="description_ar_not_blank",
        ),
        CheckConstraint(
            "description_en IS NULL OR length(trim(description_en)) >= 1",
            name="description_en_not_blank",
        ),
    )

    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    map_x: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    map_y: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    description_ar: Mapped[str | None] = mapped_column(String(400))
    description_en: Mapped[str | None] = mapped_column(String(400))


class TopicLink(Base):
    """`topic_id` comes after `after_topic_id`: the trail between two nodes."""

    __tablename__ = "topic_links"
    __table_args__ = (
        CheckConstraint("topic_id <> after_topic_id", name="not_itself"),
        Index("ix_topic_links_after_topic_id", "after_topic_id"),
    )

    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    after_topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
