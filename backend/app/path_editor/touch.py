"""`touch_path`: every owner write calls it so the "unpublished changes" chip stays true."""

from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import clock
from app.roadmap_map.models import PathProfile
from app.roadmaps.models import Path


def touch_path(session: Session, path_id: int) -> None:
    """Bump `paths.updated_at`; an edit is always later than the publish before it.

    With a frozen clock an edit and a publish share one instant, so the stamp is moved one
    microsecond past `published_at` (design: chip "Unpublished changes", ADR 0008).
    """
    stamp = clock.now()
    published_at = session.scalar(
        select(PathProfile.published_at).where(PathProfile.path_id == path_id)
    )
    if published_at is not None and stamp <= published_at:
        stamp = published_at + timedelta(microseconds=1)
    session.execute(update(Path).where(Path.id == path_id).values(updated_at=stamp))
