"""Demo target for dev and test databases (not production): `nour@tadrij.example` also aims for
Essentials on data-analysis, saved before her web-development target so web stays "Continue"."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.service import account_with_email
from app.core.settings import get_settings
from app.onboarding.models import PathTarget
from app.roadmaps.models import Path

DEPENDS_ON = ("auth", "roadmaps", "my_roadmap")

EMAIL = "nour@tadrij.example"
PATH_SLUG = "data-analysis"
TARGET_DEPTH = 1
SAVED_AT = datetime.fromisoformat("2026-10-14T18:00:00+03:00")  # design S02: two paths


def seed(session: Session) -> None:
    """Insert the target once; skips quietly when the account or path is absent."""
    if get_settings().is_production:
        return
    account = account_with_email(session, EMAIL)
    path_id = session.scalar(select(Path.id).where(Path.slug == PATH_SLUG))
    if account is None or path_id is None:
        return
    session.execute(
        insert(PathTarget)
        .values(account_id=account.id, path_id=path_id, depth=TARGET_DEPTH, updated_at=SAVED_AT)
        .on_conflict_do_nothing()
    )
