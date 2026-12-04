"""Seed two open reports (design A05) on accepted sample contributions; idempotent.

Reporters `muna` and `nour` report contributions of other authors; nothing is hidden, so the
public counts other specs assert stay as they are. Nothing is seeded in production.
"""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin_contributions.models import ContributionReport
from app.auth import service
from app.contributions.models import Contribution
from app.contributions.seed import SAMPLE_URL
from app.core import clock
from app.core.settings import get_settings

DEPENDS_ON = ("auth", "contributions", "admin_users")


@dataclass(frozen=True)
class SampleReport:
    """One open report: the reporter, the sample contribution's key and the reason."""

    reporter_email: str
    contribution_key: str
    reason: str
    age: timedelta


# design note: A05 "بلاغات عن مساهمات منشورة", two open reports
SAMPLE_REPORTS = (
    SampleReport(
        "muna@tadrij.example",
        "async-await",
        "الرابط يفتح صفحة قديمة لا تطابق العنوان.",
        timedelta(hours=5),
    ),
    SampleReport(
        "nour@tadrij.example",
        "react-todo",
        "الفيديو يستخدم إصداراً قديماً من المكتبة.",
        timedelta(days=1),
    ),
)


def seed(session: Session) -> None:
    """Add the sample reports that are missing."""
    if get_settings().is_production:
        return
    for sample in SAMPLE_REPORTS:
        _insert_missing(session, sample)


def _insert_missing(session: Session, sample: SampleReport) -> None:
    reporter = service.account_with_email(session, sample.reporter_email)
    contribution_id = session.scalar(
        select(Contribution.id).where(
            Contribution.url == SAMPLE_URL.format(key=sample.contribution_key)
        )
    )
    if reporter is None or contribution_id is None:
        raise RuntimeError(f"sample report of {sample.contribution_key} cannot be seeded")
    exists = session.scalar(
        select(ContributionReport.id).where(
            ContributionReport.contribution_id == contribution_id,
            ContributionReport.reporter_account_id == reporter.id,
        )
    )
    if exists is None:
        session.add(
            ContributionReport(
                contribution_id=contribution_id,
                reporter_account_id=reporter.id,
                reason=sample.reason,
                created_at=clock.now() - sample.age,
            )
        )
