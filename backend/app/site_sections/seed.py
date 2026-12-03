"""Seed: under the frozen clock every section is visible; otherwise the migration owns the state."""

from sqlalchemy.orm import Session

from app.core import clock
from app.core.settings import get_settings
from app.site_sections.keys import DEFAULT_POSITIONS, SectionKey
from app.site_sections.models import SiteSection


def seed(session: Session) -> None:
    """With `MASAR_NOW` set (tests, e2e) show every section; with it unset change nothing, so a
    dev edit survives reseeding. Idempotent."""
    if get_settings().masar_now is None:
        return
    for key in SectionKey:
        row = session.get(SiteSection, key.value)
        if row is None:
            row = SiteSection(
                key=key.value, position=DEFAULT_POSITIONS[key], updated_at=clock.now()
            )
        row.visible = True
        session.add(row)
