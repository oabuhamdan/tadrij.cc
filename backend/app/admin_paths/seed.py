"""Seed the backup owners of two sample paths (design A03); idempotent, dev and test only."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.roadmaps.models import Path
from app.trainers.models import Trainer

DEPENDS_ON = ("trainers", "roadmaps")

# design note: A03 lists Omar as web-development's backup and Reem as data-analysis's
BACKUP_OWNERS = (("web-development", "omar-khatib"), ("data-analysis", "reem-zoubi"))


def seed(session: Session) -> None:
    """Name the backups where the path has none; an admin's later change is kept."""
    if get_settings().is_production:
        return
    for path_slug, trainer_slug in BACKUP_OWNERS:
        trainer_id = session.scalar(select(Trainer.id).where(Trainer.slug == trainer_slug))
        if trainer_id is None:
            continue
        session.execute(
            update(Path)
            .where(
                Path.slug == path_slug,
                Path.backup_owner_id.is_(None),
                Path.owner_id.is_not(None),
                Path.owner_id != trainer_id,
            )
            .values(backup_owner_id=trainer_id)
        )
