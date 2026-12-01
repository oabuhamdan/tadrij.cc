"""Seed the design's three sample paths (P02): web, data, and the coming-soon mobile path."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.fields import sample_hvac
from app.fields.models import Field
from app.roadmaps.models import Path, Topic
from app.trainers.models import Trainer

DEPENDS_ON = ("trainers", "fields")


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
    cover_url: str | None  # media key; None shows the placeholder
    field_slug: str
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
        "seed/web-development/640/360",
        "software",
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
        "seed/data-analysis/640/360",
        "data",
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
        None,
        "software",
        None,
        None,
        3,
    ),
    SamplePath(*sample_hvac.PATH),  # the non-tech sample (Decision "Any field")
)


@dataclass(frozen=True)
class SampleTopic:
    """One stop: slug, titles (map name, then compact name) and its place on the route."""

    slug: str
    title_ar: str
    title_en: str
    short_ar: str
    short_en: str
    step: int
    position: int


def _t(
    slug: str, ar: str, en: str, step: int, position: int, short: tuple[str, str] | None = None
) -> SampleTopic:
    short_ar, short_en = short or (ar, en)
    return SampleTopic(slug, ar, en, short_ar, short_en, step, position)


SAMPLE_TOPICS: dict[str, tuple[SampleTopic, ...]] = {
    "web-development": (
        _t(
            "html",
            "أساسيات HTML و CSS",
            "HTML and CSS basics",
            1,
            1,
            ("HTML و CSS", "HTML and CSS"),
        ),
        _t(
            "javascript",
            "أساسيات JavaScript",
            "JavaScript basics",
            2,
            1,
            ("JavaScript", "JavaScript"),
        ),
        _t("git", "Git و GitHub", "Git and GitHub", 3, 1),
        _t("react", "React", "React", 4, 1),
        _t("node", "Node.js", "Node.js", 4, 2),
        _t("projects", "بناء المشاريع", "Building projects", 5, 1, ("المشاريع", "Projects")),
        _t("databases", "قواعد البيانات", "Databases", 5, 2),
        _t("deployment", "النشر", "Deployment", 6, 1),
        _t("apis", "واجهات API", "APIs", 6, 2, ("API", "API")),
    ),
    "data-analysis": (
        _t("excel", "Excel", "Excel", 1, 1),
        _t("sql", "SQL", "SQL", 2, 1),
        _t("python", "Python للبيانات", "Python for data", 3, 1),
        _t("power-bi", "Power BI", "Power BI", 4, 1),
        _t("statistics", "الإحصاء", "Statistics", 4, 2),
    ),
    sample_hvac.PATH_SLUG: tuple(_t(*topic) for topic in sample_hvac.TOPICS),
}


def seed(session: Session) -> None:
    """Upsert the sample paths on `slug` and their topics on `(path, slug)`; idempotent."""
    now = clock.now()
    for sample in SAMPLE_PATHS:
        path = session.scalar(select(Path).where(Path.slug == sample.slug))
        if path is None:
            path = Path(slug=sample.slug, created_at=now, updated_at=now)
        _apply(session, path, sample)
        session.add(path)
        session.flush()
        for sample_topic in SAMPLE_TOPICS.get(sample.slug, ()):
            _upsert_topic(session, path.id, sample_topic)


def _upsert_topic(session: Session, path_id: int, sample: SampleTopic) -> None:
    topic = session.scalar(select(Topic).where(Topic.path_id == path_id, Topic.slug == sample.slug))
    if topic is None:
        topic = Topic(path_id=path_id, slug=sample.slug)
    topic.kind = "topic"
    topic.title_ar, topic.title_en = sample.title_ar, sample.title_en
    topic.short_title_ar, topic.short_title_en = sample.short_ar, sample.short_en
    topic.step, topic.step_position = sample.step, sample.position
    session.add(topic)


def _apply(session: Session, path: Path, sample: SamplePath) -> None:
    owner_id = None
    if sample.owner_slug is not None:
        owner_id = session.scalar(select(Trainer.id).where(Trainer.slug == sample.owner_slug))
    hours = sample.hours or (None, None, None)
    path.field_id = session.scalars(select(Field.id).where(Field.slug == sample.field_slug)).one()
    path.title_ar, path.title_en = sample.title_ar, sample.title_en
    path.summary_ar, path.summary_en = sample.summary_ar, sample.summary_en
    path.status, path.audience, path.cover_url = sample.status, sample.audience, sample.cover_url
    path.owner_id = owner_id
    path.hours_essentials, path.hours_practitioner, path.hours_mastery = hours
    path.display_order = sample.display_order
