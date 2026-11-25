"""Onboarding rules shared by the routes of this feature."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.roadmaps.models import Path


def live_path_by_slug(session: Session, slug: str) -> Path | None:
    """The path with this slug when it is live; a draft, coming-soon or unknown slug is None,
    so nothing leaks about existence (as the map)."""
    return session.scalars(
        select(Path).where(Path.slug == slug, Path.status == "live")
    ).one_or_none()
