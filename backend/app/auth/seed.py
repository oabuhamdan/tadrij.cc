"""Demo accounts for dev and test databases (spec feature 3 `roles`); production seeds none.

Names are the design's sample people (A02 Users). The password is `DEMO_ACCOUNT_PASSWORD`,
hashed only when the account is created: an existing account keeps its password.
"""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.auth import service
from app.auth.schemas import Role, SignUpForm
from app.core.settings import Settings, get_settings


@dataclass(frozen=True)
class DemoAccount:
    """One demo person and the stored roles they carry."""

    display_name: str
    email: str
    roles: tuple[Role, ...]


DEMO_ACCOUNTS = (
    DemoAccount("نور سليمان", "nour@tadrij.example", ()),
    DemoAccount("ليلى حدّاد", "layla@tadrij.example", (Role.trainer,)),
    DemoAccount("منى العمري", "muna@tadrij.example", (Role.admin,)),
)


def seed(session: Session) -> None:
    """Seed the demo accounts with the process settings."""
    seed_demo_accounts(session, get_settings())


def seed_demo_accounts(session: Session, settings: Settings) -> None:
    """Upsert each demo account on its email and its roles; nothing in production."""
    if settings.is_production:
        return
    for demo in DEMO_ACCOUNTS:
        account_id = _demo_account_id(session, demo, settings.demo_account_password)
        for role in demo.roles:
            service.grant_role(session, account_id, role)


def _demo_account_id(session: Session, demo: DemoAccount, password: str) -> int:
    """The id of the demo account, created (and its password hashed) only when missing."""
    existing = service.account_with_email(session, demo.email)
    if existing is not None:
        return existing.id
    form = SignUpForm(display_name=demo.display_name, email=demo.email, password=password)
    created = service.create_account(session, form)
    if created is None:
        raise RuntimeError("demo account appeared while seeding")
    return created.id
