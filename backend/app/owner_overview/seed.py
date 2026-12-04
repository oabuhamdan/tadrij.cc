"""Demo progress of existing demo accounts on web-development for the owner overview (dev, test).

Adds no accounts (the admin directory counts them): ahmad, omar, khaled and sara get progress
beside nour's (item 7), so Layla's overview has students, some of them stalled.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth.service import account_with_email
from app.core.settings import get_settings
from app.my_roadmap.models import LevelCompletion
from app.onboarding.models import PathTarget
from app.roadmaps.models import Path, Topic

DEPENDS_ON = ("auth", "admin_users", "roadmaps", "roadmap_map", "my_roadmap")

PATH_SLUG = "web-development"
LAST_DAY = datetime.fromisoformat("2026-10-20T18:00:00+03:00")  # the frozen day, ADR 0004


@dataclass(frozen=True)
class Progress:
    """One demo student: target depth, levels finished (in order) and days since the last one.

    Earlier levels were finished one day apart before the last.
    """

    email: str
    target: int
    finished: tuple[tuple[str, int], ...]
    idle_days: int


PROGRESS = (
    Progress(
        "ahmad@tadrij.example",
        2,
        (("html", 1), ("html", 2), ("javascript", 1), ("javascript", 2), ("git", 1)),
        14,
    ),
    Progress("omar@tadrij.example", 1, (("html", 1), ("javascript", 1), ("git", 1)), 12),
    Progress("khaled@tadrij.example", 3, (("html", 1), ("javascript", 1)), 10),
    Progress("sara@tadrij.example", 2, (("html", 1), ("javascript", 1), ("git", 1)), 2),
)


def seed(session: Session) -> None:
    """Insert the demo progress once; nothing in production, quiet when an account is absent."""
    if get_settings().is_production:
        return
    path = session.scalars(select(Path).where(Path.slug == PATH_SLUG)).one_or_none()
    if path is None:
        return
    topics = dict(
        session.execute(select(Topic.slug, Topic.id).where(Topic.path_id == path.id)).all()
    )
    for demo in PROGRESS:
        account = account_with_email(session, demo.email)
        if account is None:
            continue
        last = LAST_DAY - timedelta(days=demo.idle_days)
        session.execute(
            insert(PathTarget)
            .values(account_id=account.id, path_id=path.id, depth=demo.target, updated_at=last)
            .on_conflict_do_nothing()
        )
        for index, (slug, depth) in enumerate(demo.finished):
            if slug not in topics:
                continue
            at = last - timedelta(days=len(demo.finished) - 1 - index)
            session.execute(
                insert(LevelCompletion)
                .values(account_id=account.id, topic_id=topics[slug], depth=depth, completed_at=at)
                .on_conflict_do_nothing()
            )
