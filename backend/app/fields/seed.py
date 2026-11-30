"""Seed the sample fields: software, data and mechanical engineering (Decision "Any field")."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.fields.models import Field


@dataclass(frozen=True)
class SampleField:
    """The stored values of one sample field."""

    slug: str
    name_ar: str
    name_en: str
    display_order: int


SAMPLE_FIELDS = (
    SampleField("software", "تطوير البرمجيات", "Software development", 1),
    SampleField("data", "البيانات", "Data", 2),
    SampleField("mechanical-engineering", "الهندسة الميكانيكية", "Mechanical engineering", 3),
)


def seed(session: Session) -> None:
    """Upsert the sample fields on `slug`; idempotent."""
    now = clock.now()
    for sample in SAMPLE_FIELDS:
        field = session.scalar(select(Field).where(Field.slug == sample.slug))
        if field is None:
            field = Field(slug=sample.slug, created_at=now, updated_at=now)
        field.name_ar, field.name_en = sample.name_ar, sample.name_en
        field.display_order = sample.display_order
        session.add(field)
