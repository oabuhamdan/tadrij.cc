"""Seed the review queue of `web-development` (design O06: five waiting); idempotent.

Layla's queue already holds Nour's "closures" (contributions seed); four more suggestions join
it. Sara's resends a link the accepted `merge-conflicts` sample already has (only `www.` and a
query string differ), so the duplicate warning shows. Rows are inserted only when missing
(`(account, topic, depth, url)`); nothing is seeded in production.
"""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import service
from app.contributions.models import Contribution
from app.core import clock
from app.core.settings import get_settings
from app.roadmaps.models import Path, Topic

DEPENDS_ON = ("contributions",)
PATH_SLUG = "web-development"


@dataclass(frozen=True)
class Waiting:
    """One suggestion that waits for the owner, sent `age` before seeding."""

    email: str
    topic: str
    depth: int
    kind: str
    title: str
    reason: str
    url: str
    age: timedelta


# design note: O06 queue (ages 2 days, 1 day, hours, today); levels exist in the seed
WAITING = (
    Waiting(
        "omar@tadrij.example",
        "javascript",
        3,
        "article",
        "مثال محلول لمشروع الـ API",
        "مشروع كامل بالحل يربط بين الدروس.",
        "https://example.org/tadrij/community/api-example",
        timedelta(days=2),
    ),
    Waiting(
        "sara@tadrij.example",
        "git",
        1,
        "exercise",
        "تمرين حلّ التعارضات في Git",
        "تمرين عملي على الدمج وحلّ التعارض.",
        "https://www.example.org/tadrij/community/merge-conflicts?ref=share",
        timedelta(days=1),
    ),
    Waiting(
        "omar@tadrij.example",
        "react",
        1,
        "article",
        "ملخّص مفاهيم React الأساسية",
        "ملخّص قصير يجمع المكوّنات والحالة والخصائص.",
        "https://example.org/tadrij/community/react-summary",
        timedelta(hours=9),
    ),
    Waiting(
        "khaled@tadrij.example",
        "html",
        3,
        "exercise",
        "تمرين بناء صفحة متجاوبة كاملة",
        "تمرين متقدّم يختبر ما تعلّمته في التخطيطات.",
        "https://example.org/tadrij/community/responsive-page",
        timedelta(minutes=20),
    ),
)


def seed(session: Session) -> None:
    """Create the four extra waiting suggestions."""
    if get_settings().is_production:
        return
    topics = dict(
        session.execute(select(Topic.slug, Topic.id).join(Path).where(Path.slug == PATH_SLUG)).all()
    )
    for sample in WAITING:
        author = service.account_with_email(session, sample.email)
        if author is None:
            raise RuntimeError(f"demo author {sample.email} is not seeded")
        _insert_missing(session, sample, author.id, topics[sample.topic])


def _insert_missing(session: Session, sample: Waiting, account_id: int, topic_id: int) -> None:
    exists = session.scalar(
        select(Contribution.id).where(
            Contribution.account_id == account_id,
            Contribution.topic_id == topic_id,
            Contribution.depth == sample.depth,
            Contribution.url == sample.url,
        )
    )
    if exists is not None:
        return
    session.add(
        Contribution(
            account_id=account_id,
            topic_id=topic_id,
            depth=sample.depth,
            kind=sample.kind,
            title=sample.title,
            url=sample.url,
            reason=sample.reason,
            status="in_review",
            submitted_at=clock.now() - sample.age,
        )
    )
