"""Seed the design's three sample paths (P02): web, data, and the coming-soon mobile path."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.roadmaps.models import Path
from app.trainers.models import Trainer

DEPENDS_ON = ("trainers",)


@dataclass(frozen=True)
class SamplePath:
    """The stored values of one sample path."""

    slug: str
    title_ar: str
    title_en: str
    summary_ar: str
    summary_en: str
    status: str
    audience: str | None
    cover_kind: str
    owner_slug: str | None
    hours: tuple[int, int, int] | None
    display_order: int


SAMPLE_PATHS = (
    SamplePath(
        "web-development",
        "تطوير الويب",
        "Web Development",
        "من أول سطر HTML إلى أول وظيفة. بعد Git تختار بين الواجهات الأمامية والخلفية.",
        "From your first line of HTML to your first job."
        " After Git you choose between front end and back end.",
        "live",
        "beginner",
        "web",
        "layla-haddad",
        (22, 85, 160),
        1,
    ),
    SamplePath(
        "data-analysis",
        "تحليل البيانات",
        "Data Analysis",
        "Excel و SQL و Python، ثم تختار بين التصوير البصري بـ Power BI أو الإحصاء.",
        "Excel, SQL and Python, then you choose between visualisation with Power BI or statistics.",
        "live",
        "beginner",
        "bi",
        "sara-mansour",
        (18, 60, 120),
        2,
    ),
    SamplePath(
        "mobile-development",
        "تطوير تطبيقات الجوال",
        "Mobile App Development",
        "المدرّبون يرسمون هذا الطريق الآن. أخبرنا لنرسل لك عند افتتاحه.",
        "Trainers are drawing this path right now. Tell us and we will let you know when it opens.",
        "coming_soon",
        None,
        "mobile",
        None,
        None,
        3,
    ),
)


def seed(session: Session) -> None:
    """Upsert the sample paths on `slug`; running twice changes nothing."""
    now = clock.now()
    for sample in SAMPLE_PATHS:
        path = session.scalar(select(Path).where(Path.slug == sample.slug))
        if path is None:
            path = Path(slug=sample.slug, created_at=now, updated_at=now)
        _apply(session, path, sample)
        session.add(path)


def _apply(session: Session, path: Path, sample: SamplePath) -> None:
    owner_id = None
    if sample.owner_slug is not None:
        owner_id = session.scalar(select(Trainer.id).where(Trainer.slug == sample.owner_slug))
    hours = sample.hours or (None, None, None)
    path.title_ar, path.title_en = sample.title_ar, sample.title_en
    path.summary_ar, path.summary_en = sample.summary_ar, sample.summary_en
    path.status, path.audience, path.cover_kind = sample.status, sample.audience, sample.cover_kind
    path.owner_id = owner_id
    path.hours_essentials, path.hours_practitioner, path.hours_mastery = hours
    path.display_order = sample.display_order
