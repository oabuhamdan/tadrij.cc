"""Tables that extend `paths` and `topics` for the map (one-to-one or child tables)."""

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

LINK_KINDS = ("discord", "telegram", "whatsapp", "github", "youtube", "link")
MAX_COORDINATE = 2000


class PathProfile(Base):
    """What the map header adds to a path: when it was last reviewed, and when its owner
    last published (the path editor, ADR 0008)."""

    __tablename__ = "path_profile"

    path_id: Mapped[int] = mapped_column(
        ForeignKey("paths.id", ondelete="CASCADE"), primary_key=True
    )
    last_reviewed_on: Mapped[date | None] = mapped_column(Date)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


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


class TopicDepthPosition(Base):
    """Where a node is drawn at one depth when that differs from its base `topic_profile`
    position (depth-maps); without a row the base position applies."""

    __tablename__ = "topic_depth_positions"
    __table_args__ = (
        CheckConstraint("depth BETWEEN 1 AND 3", name="depth_in_range"),
        CheckConstraint(f"map_x BETWEEN 0 AND {MAX_COORDINATE}", name="map_x_in_range"),
        CheckConstraint(f"map_y BETWEEN 0 AND {MAX_COORDINATE}", name="map_y_in_range"),
    )

    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True
    )
    depth: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    map_x: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    map_y: Mapped[int] = mapped_column(SmallInteger, nullable=False)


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


RESOURCE_KINDS = ("video", "article", "book", "project")


def _not_blank(*columns: str) -> list[CheckConstraint]:
    """One `length(trim(col)) >= 1` check per column, named `<col>_not_blank`."""
    return [CheckConstraint(f"length(trim({c})) >= 1", name=f"{c}_not_blank") for c in columns]


class TopicLevel(Base):
    """One depth of a topic (1 essentials, 2 practitioner, 3 mastery): summary and hours."""

    __tablename__ = "topic_levels"
    __table_args__ = (
        CheckConstraint("depth BETWEEN 1 AND 3", name="depth_in_range"),
        CheckConstraint("hours BETWEEN 1 AND 500", name="hours_in_range"),
        *_not_blank("summary_ar", "summary_en"),
        UniqueConstraint("topic_id", "depth"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"))
    depth: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    summary_ar: Mapped[str] = mapped_column(String(300), nullable=False)
    summary_en: Mapped[str] = mapped_column(String(300), nullable=False)
    hours: Mapped[int] = mapped_column(SmallInteger, nullable=False)


class LevelOutcome(Base):
    """One thing the reader can do after the level ("After this level you can")."""

    __tablename__ = "level_outcomes"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 10", name="position_in_range"),
        *_not_blank("text_ar", "text_en"),
    )

    level_id: Mapped[int] = mapped_column(
        ForeignKey("topic_levels.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    text_ar: Mapped[str] = mapped_column(String(200), nullable=False)
    text_en: Mapped[str] = mapped_column(String(200), nullable=False)


class LevelChecklistItem(Base):
    """One item of "to finish this level"."""

    __tablename__ = "level_checklist_items"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 10", name="position_in_range"),
        *_not_blank("text_ar", "text_en"),
    )

    level_id: Mapped[int] = mapped_column(
        ForeignKey("topic_levels.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    text_ar: Mapped[str] = mapped_column(String(200), nullable=False)
    text_en: Mapped[str] = mapped_column(String(200), nullable=False)


class Resource(Base):
    """A source to study at one level; a `project` has no url (it only expands its details)."""

    __tablename__ = "resources"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 20", name="position_in_range"),
        CheckConstraint(
            "kind IN (" + ", ".join(repr(k) for k in RESOURCE_KINDS) + ")", name="kind_known"
        ),
        CheckConstraint("kind = 'project' OR url IS NOT NULL", name="url_unless_project"),
        CheckConstraint("language IN ('ar', 'en')", name="language_known"),
        CheckConstraint("kind <> 'project' OR language = 'ar'", name="project_is_arabic"),
        *_not_blank("title_ar", "title_en"),
        UniqueConstraint("level_id", "position"),
        # the "Missing in Arabic" page lists only the English rows
        Index("ix_resources_english", "level_id", postgresql_where=text("language = 'en'")),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    level_id: Mapped[int] = mapped_column(
        ForeignKey("topic_levels.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    title_ar: Mapped[str] = mapped_column(String(160), nullable=False)
    title_en: Mapped[str] = mapped_column(String(160), nullable=False)
    meta_ar: Mapped[str | None] = mapped_column(String(160))
    meta_en: Mapped[str | None] = mapped_column(String(160))
    url: Mapped[str | None] = mapped_column(String(2048))
    language: Mapped[str] = mapped_column(String(2), nullable=False, server_default="ar")
    about_ar: Mapped[str | None] = mapped_column(String(500))
    about_en: Mapped[str | None] = mapped_column(String(500))
    done_when_ar: Mapped[str | None] = mapped_column(String(300))
    done_when_en: Mapped[str | None] = mapped_column(String(300))
    tip_ar: Mapped[str | None] = mapped_column(String(300))
    tip_en: Mapped[str | None] = mapped_column(String(300))


class ResourceStep(Base):
    """One numbered step of a resource's details."""

    __tablename__ = "resource_steps"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 10", name="position_in_range"),
        *_not_blank("text_ar", "text_en"),
    )

    resource_id: Mapped[int] = mapped_column(
        ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    text_ar: Mapped[str] = mapped_column(String(200), nullable=False)
    text_en: Mapped[str] = mapped_column(String(200), nullable=False)


class ResourceLink(Base):
    """An extra labelled link in a resource's details."""

    __tablename__ = "resource_links"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 5", name="position_in_range"),
        *_not_blank("label_ar", "label_en"),
    )

    resource_id: Mapped[int] = mapped_column(
        ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    label_ar: Mapped[str] = mapped_column(String(80), nullable=False)
    label_en: Mapped[str] = mapped_column(String(80), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
