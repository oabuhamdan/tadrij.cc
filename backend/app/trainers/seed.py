"""Seed the two trainers of the design's sample paths (P02, P09)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.trainers.models import Trainer

SAMPLE_TRAINERS = (
    ("layla-haddad", "ليلى حدّاد", "Layla Haddad", "p01"),
    ("sara-mansour", "سارة منصور", "Sara Mansour", "p02"),
)


def seed(session: Session) -> None:
    """Upsert the sample trainers on `slug`; running twice changes nothing."""
    for slug, name_ar, name_en, portrait in SAMPLE_TRAINERS:
        trainer = session.scalar(select(Trainer).where(Trainer.slug == slug))
        if trainer is None:
            trainer = Trainer(slug=slug, created_at=clock.now())
        trainer.name_ar = name_ar
        trainer.name_en = name_en
        trainer.portrait = portrait
        session.add(trainer)
