"""Shared lookups of the topic writes: lock the path, find a node inside it."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.roadmaps.models import Path, Topic


def lock_path(session: Session, path_id: int) -> None:
    """Take the path row's lock so two edits of one path never interleave."""
    session.execute(select(Path.id).where(Path.id == path_id).with_for_update())


def find_topic(session: Session, path_id: int, slug: str) -> Topic:
    """The node `slug` of this path; 404 `topic_not_found` (never one of another path)."""
    topic = session.scalar(select(Topic).where(Topic.path_id == path_id, Topic.slug == slug))
    if topic is None:
        raise ApiError(404, "topic_not_found", "This topic does not exist.")
    return topic
