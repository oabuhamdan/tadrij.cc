"""Seed the design's six sample trainers (P09, P10) with their tags and links."""

from dataclasses import dataclass, field

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import clock
from app.fields import sample_hvac
from app.fields.models import Field
from app.trainers.models import Trainer, TrainerExpertise, TrainerLink

DEPENDS_ON = ("fields",)


@dataclass(frozen=True)
class SampleTrainer:
    """The stored values of one sample trainer; `tags` are (Arabic, English) labels."""

    slug: str
    name_ar: str
    name_en: str
    portrait: str
    role_ar: str
    role_en: str
    field_slug: str
    tags: tuple[tuple[str, str], ...]
    years: int | None = None
    bio_ar: str | None = None
    bio_en: str | None = None
    links: dict[str, str] = field(default_factory=dict)


SAMPLE_TRAINERS = (
    SampleTrainer(
        "layla-haddad",
        "ليلى حدّاد",
        "Layla Haddad",
        "p01",
        "مهندسة واجهات أمامية",
        "Front-end engineer",
        "software",
        (("JavaScript", "JavaScript"), ("React", "React"), ("إمكانية الوصول", "Accessibility")),
        9,
        "بدأت ليلى تعلّم البرمجة وحدها، وتعرف تماماً شعور «من أين أبدأ؟». تعمل اليوم على واجهات"
        " منتجات يستخدمها الملايين، وتحب أن تبني الشيء أمامك خطوة بخطوة.",
        'Layla taught herself to code and knows exactly what "where do I start?" feels like.'
        " Today she works on interfaces used by millions, and likes to build things in front of"
        " you, step by step.",
        {
            "linkedin": "https://www.linkedin.com/in/layla-haddad-sample",
            "github": "https://github.com/layla-haddad-sample",
        },
    ),
    SampleTrainer(
        "sara-mansour",
        "سارة منصور",
        "Sara Mansour",
        "p02",
        "محلّلة بيانات",
        "Data analyst",
        "data",
        (("SQL", "SQL"), ("Excel", "Excel")),
    ),
    SampleTrainer(
        "omar-khatib",
        "عمر الخطيب",
        "Omar Khatib",
        "p03",
        "مطوّر واجهات خلفية",
        "Back-end developer",
        "software",
        (("Node.js", "Node.js"), ("APIs", "APIs")),
    ),
    SampleTrainer(
        "yousef-ali",
        "يوسف العلي",
        "Yousef Ali",
        "p04",
        "مهندس DevOps",
        "DevOps engineer",
        "software",
        (("Git", "Git"), ("النشر", "Deployment")),
    ),
    SampleTrainer(
        "reem-zoubi",
        "ريم الزعبي",
        "Reem Zoubi",
        "p05",
        "عالمة بيانات",
        "Data scientist",
        "data",
        (("Python", "Python"), ("الإحصاء", "Statistics")),
    ),
    SampleTrainer(
        "khaled-nasser",
        "خالد ناصر",
        "Khaled Nasser",
        "p06",
        "مستشار ذكاء أعمال",
        "Business intelligence consultant",
        "data",
        (("Power BI", "Power BI"),),
    ),
    SampleTrainer(*sample_hvac.TRAINER),  # the non-tech sample (Decision "Any field")
)


def field_id_for(session: Session, slug: str) -> int:
    """The id of the seeded field `slug` (the `fields` seed runs first)."""
    return session.scalars(select(Field.id).where(Field.slug == slug)).one()


def seed(session: Session) -> None:
    """Upsert the sample trainers on `slug`, their tags on position and links on kind."""
    for order, sample in enumerate(SAMPLE_TRAINERS, start=1):
        trainer = session.scalar(select(Trainer).where(Trainer.slug == sample.slug))
        if trainer is None:
            trainer = Trainer(slug=sample.slug, created_at=clock.now())
        trainer.name_ar, trainer.name_en = sample.name_ar, sample.name_en
        trainer.portrait = sample.portrait
        trainer.role_ar, trainer.role_en = sample.role_ar, sample.role_en
        trainer.field_id = field_id_for(session, sample.field_slug)
        trainer.years_experience = sample.years
        trainer.bio_ar, trainer.bio_en = sample.bio_ar, sample.bio_en
        trainer.display_order = order
        session.add(trainer)
        session.flush()
        _seed_expertise(session, trainer.id, sample)
        _seed_links(session, trainer.id, sample)


def _seed_expertise(session: Session, trainer_id: int, sample: SampleTrainer) -> None:
    """Set the tags by position and drop any beyond the sample's."""
    session.execute(
        delete(TrainerExpertise).where(
            TrainerExpertise.trainer_id == trainer_id,
            TrainerExpertise.position > len(sample.tags),
        )
    )
    for position, (label_ar, label_en) in enumerate(sample.tags, start=1):
        tag = session.scalar(
            select(TrainerExpertise).where(
                TrainerExpertise.trainer_id == trainer_id, TrainerExpertise.position == position
            )
        )
        if tag is None:
            tag = TrainerExpertise(trainer_id=trainer_id, position=position)
        tag.label_ar, tag.label_en = label_ar, label_en
        session.add(tag)


def _seed_links(session: Session, trainer_id: int, sample: SampleTrainer) -> None:
    """Set the links by kind and drop any the sample does not have."""
    session.execute(
        delete(TrainerLink).where(
            TrainerLink.trainer_id == trainer_id, TrainerLink.kind.not_in(sample.links)
        )
    )
    for kind, url in sample.links.items():
        link = session.scalar(
            select(TrainerLink).where(
                TrainerLink.trainer_id == trainer_id, TrainerLink.kind == kind
            )
        )
        if link is None:
            link = TrainerLink(trainer_id=trainer_id, kind=kind)
        link.url = url
        session.add(link)
