"""Seed A02's sample people on top of auth's demo accounts (dev and test only).

Adds the missing accounts, links trainer profiles to accounts and fixes the join dates so the
directory reads as in the design. Production seeds nothing.
"""

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth import service
from app.auth.models import Account
from app.auth.schemas import Role, SignUpForm
from app.core.settings import get_settings
from app.trainers.models import Trainer

DEPENDS_ON = ("auth", "trainers", "roadmaps", "courses")

AMMAN = ZoneInfo("Asia/Amman")


@dataclass(frozen=True)
class SamplePerson:
    """One sample account: its join month (2026, the 1st at 10:00 Amman) and trainer profile."""

    email: str
    display_name: str
    month: int
    roles: tuple[Role, ...] = ()
    trainer_slug: str | None = None


SAMPLE_PEOPLE = (
    SamplePerson("muna@masar.example", "منى العمري", 2),
    SamplePerson("layla@masar.example", "ليلى حدّاد", 3, (Role.trainer,), "layla-haddad"),
    SamplePerson("sara@masar.example", "سارة منصور", 3, (Role.trainer,), "sara-mansour"),
    SamplePerson("omar@masar.example", "عمر الخطيب", 4, (Role.trainer,), "omar-khatib"),
    SamplePerson("nour@masar.example", "نور سليمان", 9),
    SamplePerson("ahmad@masar.example", "أحمد يوسف", 10),
    SamplePerson("khaled@masar.example", "خالد ناصر", 10, (Role.trainer,), "khaled-nasser"),
)


def seed(session: Session) -> None:
    """Upsert the sample people, their profile links and join dates; nothing in production."""
    settings = get_settings()
    if settings.is_production:
        return
    for person in SAMPLE_PEOPLE:
        account_id = _account_id(session, person, settings.demo_account_password)
        for role in person.roles:
            service.grant_role(session, account_id, role)
        session.execute(
            update(Account)
            .where(Account.id == account_id)
            .values(created_at=datetime(2026, person.month, 1, 10, tzinfo=AMMAN))
        )
        if person.trainer_slug is not None:
            _link_profile(session, person.trainer_slug, account_id)


def _account_id(session: Session, person: SamplePerson, password: str) -> int:
    """The id of the account with this email, created only when missing."""
    existing = session.scalar(select(Account.id).where(Account.email == person.email))
    if existing is not None:
        return existing
    form = SignUpForm(display_name=person.display_name, email=person.email, password=password)
    created = service.create_account(session, form)
    if created is None:
        raise RuntimeError("sample account appeared while seeding")
    return created.id


def _link_profile(session: Session, slug: str, account_id: int) -> None:
    """Point the trainer profile `slug` at the account (one profile per account)."""
    session.execute(update(Trainer).where(Trainer.user_id == account_id).values(user_id=None))
    session.execute(update(Trainer).where(Trainer.slug == slug).values(user_id=account_id))
