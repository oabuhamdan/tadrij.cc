"""Demo registrations for dev and test databases (not production): `nour@tadrij.example` is
registered for the 20 Oct 18:30 GitHub session, the 22 Oct JS Q&A and the ended 18 Oct
pivot-tables session (spec Decisions, design S05)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.service import account_with_email
from app.core.settings import get_settings
from app.live.models import LiveRegistration, LiveSession

DEPENDS_ON = ("auth", "live")

EMAIL = "nour@tadrij.example"
# (session slug, registered at)
REGISTERED = (
    ("first-github-repo", datetime.fromisoformat("2026-10-17T10:00:00+03:00")),
    ("js-qa", datetime.fromisoformat("2026-10-17T11:00:00+03:00")),
    ("excel-pivot-tables", datetime.fromisoformat("2026-10-15T10:00:00+03:00")),
)


def seed(session: Session) -> None:
    """Insert the demo registrations once; skips quietly when the account or a session is absent."""
    if get_settings().is_production:
        return
    account = account_with_email(session, EMAIL)
    if account is None:
        return
    for slug, registered_at in REGISTERED:
        session_id = session.scalars(
            select(LiveSession.id).where(LiveSession.slug == slug)
        ).one_or_none()
        if session_id is None:
            continue
        session.execute(
            insert(LiveRegistration)
            .values(session_id=session_id, account_id=account.id, created_at=registered_at)
            .on_conflict_do_nothing()
        )
