"""Demo student progress for dev and test databases (not production): `nour@tadrij.example`
aims for Practitioner on web-development and finished html 1-2 and javascript 1."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.service import account_with_email
from app.core.settings import get_settings
from app.my_roadmap.models import LevelCompletion
from app.onboarding.models import PathTarget
from app.roadmaps.models import Path, Topic

DEPENDS_ON = ("auth", "roadmap_map", "roadmaps")

EMAIL = "nour@tadrij.example"
PATH_SLUG = "web-development"
TARGET_DEPTH = 2
# design sample: (topic slug, depth, completed at), 2026-10-12 to 2026-10-18 at 18:00 +03:00.
COMPLETIONS = (
    ("html", 1, datetime.fromisoformat("2026-10-12T18:00:00+03:00")),
    ("html", 2, datetime.fromisoformat("2026-10-15T18:00:00+03:00")),
    ("javascript", 1, datetime.fromisoformat("2026-10-18T18:00:00+03:00")),
)


def seed(session: Session) -> None:
    """Insert the demo progress once; skips quietly when the account, path or a topic is absent."""
    if get_settings().is_production:
        return
    account = account_with_email(session, EMAIL)
    path = session.scalars(select(Path).where(Path.slug == PATH_SLUG)).one_or_none()
    if account is None or path is None:
        return
    session.execute(
        insert(PathTarget)
        .values(
            account_id=account.id,
            path_id=path.id,
            depth=TARGET_DEPTH,
            updated_at=COMPLETIONS[-1][2],
        )
        .on_conflict_do_nothing()
    )
    topics = {
        slug: topic_id
        for slug, topic_id in session.execute(
            select(Topic.slug, Topic.id).where(Topic.path_id == path.id)
        )
    }
    for slug, depth, at in COMPLETIONS:
        if slug in topics:
            session.execute(
                insert(LevelCompletion)
                .values(account_id=account.id, topic_id=topics[slug], depth=depth, completed_at=at)
                .on_conflict_do_nothing()
            )
