"""The admin's side of reports: list, hide, keep, undo and restore (spec feature 1 `reports`).

Every write locks the contribution row `FOR UPDATE` first, so two admins acting on the same
contribution end consistent, and repeating a write answers with the current state.
"""

import logging
from dataclasses import dataclass
from typing import Literal, cast

from sqlalchemy import Row, Select, func, select, update
from sqlalchemy.orm import Session

from app.admin_contributions.models import ContributionReport
from app.admin_contributions.schemas import (
    AdminContribAuthor,
    AdminContribRef,
    AdminContribReport,
    AdminContribReportPage,
    AdminContribRestored,
    AdminContribTarget,
    ReportStateFilter,
)
from app.auth.models import Account
from app.contributions.models import Contribution
from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.core.pagination import PageParams
from app.roadmaps.models import Path, Topic

logger = logging.getLogger("tadrij.admin")

_ReportRow = Row[ContributionReport, Contribution, Account, Topic, Path]
_ReportSelect = Select[ContributionReport, Contribution, Account, Topic, Path]


@dataclass(frozen=True)
class _Located:
    """The contribution a report is about, found before the lock is taken."""

    report_id: int
    contribution_id: int


def _report_query() -> _ReportSelect:
    """Reports with their contribution, author, topic and path in one statement."""
    return (
        select(ContributionReport, Contribution, Account, Topic, Path)
        .join(Contribution, Contribution.id == ContributionReport.contribution_id)
        .join(Account, Account.id == Contribution.account_id)
        .join(Topic, Topic.id == Contribution.topic_id)
        .join(Path, Path.id == Topic.path_id)
    )


def _state(report: ContributionReport) -> str:
    return report.resolution or "open"


def _to_schema(row: _ReportRow) -> AdminContribReport:
    report, contribution, author, topic, path = row
    return AdminContribReport(
        id=report.id,
        state=cast(Literal["open", "hidden", "kept"], _state(report)),
        reason=report.reason,
        reported_at=report.created_at,
        contribution=AdminContribTarget(
            id=contribution.id,
            title=contribution.title,
            author=AdminContribAuthor(name=author.display_name),
            path=AdminContribRef(
                slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en)
            ),
            topic=AdminContribRef(
                slug=topic.slug, title=Localized(ar=topic.title_ar, en=topic.title_en)
            ),
            hidden=contribution.hidden_at is not None,
        ),
    )


def list_reports(
    session: Session, state: ReportStateFilter, page: PageParams
) -> AdminContribReportPage:
    """A page of reports, open first then newest; `open` counts open reports whatever `state`.

    Three queries however many rows: the page, the filtered total and the open count.
    """
    condition = {
        ReportStateFilter.all: ContributionReport.id.is_not(None),
        ReportStateFilter.open: ContributionReport.resolution.is_(None),
        ReportStateFilter.resolved: ContributionReport.resolution.is_not(None),
    }[state]
    rows = session.execute(
        _report_query()
        .where(condition)
        .order_by(
            ContributionReport.resolution.is_not(None),
            ContributionReport.created_at.desc(),
            ContributionReport.id.desc(),
        )
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    total = session.scalar(select(func.count()).select_from(ContributionReport).where(condition))
    open_count = session.scalar(
        select(func.count())
        .select_from(ContributionReport)
        .where(ContributionReport.resolution.is_(None))
    )
    return AdminContribReportPage(
        items=[_to_schema(row) for row in rows],
        total=total or 0,
        limit=page.limit,
        offset=page.offset,
        open=open_count or 0,
    )


def _locate(session: Session, report_id: int) -> _Located:
    contribution_id = session.scalar(
        select(ContributionReport.contribution_id).where(ContributionReport.id == report_id)
    )
    if contribution_id is None:
        raise ApiError(404, "report_not_found", "This report does not exist.")
    return _Located(report_id, contribution_id)


def _lock(session: Session, contribution_id: int) -> Contribution:
    """The contribution row, locked until the transaction ends."""
    return session.execute(
        select(Contribution).where(Contribution.id == contribution_id).with_for_update()
    ).scalar_one()


def _current(session: Session, report_id: int) -> ContributionReport:
    """The report re-read after the lock, so a racing admin's change is seen."""
    session.expire_all()
    return session.execute(
        select(ContributionReport).where(ContributionReport.id == report_id)
    ).scalar_one()


def _view(session: Session, report_id: int) -> AdminContribReport:
    session.expire_all()
    row = session.execute(_report_query().where(ContributionReport.id == report_id)).one()
    return _to_schema(row)


def _refuse_conflict(resolution: str | None, wanted: str) -> None:
    """409 when the report was already resolved the other way; repeating the same action is fine."""
    if resolution is not None and resolution != wanted:
        raise ApiError(
            409,
            "report_already_resolved",
            "This report was already resolved the other way; reopen it first.",
        )


def hide(session: Session, report_id: int, actor_id: int) -> AdminContribReport:
    """Hide the reported contribution and resolve all its open reports as `hidden`.

    Acts on an open report; a hidden one is returned unchanged, a kept one is 409.
    """
    located = _locate(session, report_id)
    contribution = _lock(session, located.contribution_id)
    resolution = _current(session, report_id).resolution
    _refuse_conflict(resolution, "hidden")
    if resolution is None:
        now = clock.now()
        if contribution.hidden_at is None:
            contribution.hidden_at = now
        session.execute(
            update(ContributionReport)
            .where(
                ContributionReport.contribution_id == contribution.id,
                ContributionReport.resolution.is_(None),
            )
            .values(resolution="hidden", resolved_at=now, resolved_by_account_id=actor_id)
        )
        session.flush()
        logger.info("admin.report_hidden report=%s actor=%s", report_id, actor_id)
    return _view(session, report_id)


def keep(session: Session, report_id: int, actor_id: int) -> AdminContribReport:
    """Resolve this one report as `kept`; the contribution stays public.

    Acts on an open report; a kept one is returned unchanged, a hidden one is 409.
    """
    located = _locate(session, report_id)
    _lock(session, located.contribution_id)
    report = _current(session, report_id)
    _refuse_conflict(report.resolution, "kept")
    if report.resolution is None:
        report.resolution = "kept"
        report.resolved_at = clock.now()
        report.resolved_by_account_id = actor_id
        session.flush()
        logger.info("admin.report_kept report=%s actor=%s", report_id, actor_id)
    return _view(session, report_id)


def reopen(session: Session, report_id: int, actor_id: int) -> AdminContribReport:
    """Undo a resolution: a hide restores the contribution and reopens every report it resolved.

    Hidden reports exist only while their contribution is hidden (restore turns them into
    `kept`), so all of a contribution's `hidden` reports belong to the hide being undone.
    """
    located = _locate(session, report_id)
    contribution = _lock(session, located.contribution_id)
    report = _current(session, report_id)
    if report.resolution is None:
        return _view(session, report_id)
    if report.resolution == "hidden":
        contribution.hidden_at = None
        _reopen_where(session, ContributionReport.contribution_id == contribution.id, "hidden")
    elif report.resolution == "kept":
        _reopen_where(session, ContributionReport.id == report_id, "kept")
    session.flush()
    logger.info("admin.report_reopened report=%s actor=%s", report_id, actor_id)
    return _view(session, report_id)


def _reopen_where(session: Session, scope: object, resolution: str) -> None:
    session.execute(
        update(ContributionReport)
        .where(scope, ContributionReport.resolution == resolution)  # type: ignore[arg-type]
        .values(resolution=None, resolved_at=None, resolved_by_account_id=None)
    )


def restore(session: Session, contribution_id: int, actor_id: int) -> AdminContribRestored:
    """Make a hidden contribution public again; its `hidden` reports become `kept`."""
    exists = session.scalar(select(Contribution.id).where(Contribution.id == contribution_id))
    if exists is None:
        raise ApiError(404, "contribution_not_found", "This contribution does not exist.")
    contribution = _lock(session, contribution_id)
    contribution.hidden_at = None
    session.execute(
        update(ContributionReport)
        .where(
            ContributionReport.contribution_id == contribution_id,
            ContributionReport.resolution == "hidden",
        )
        .values(resolution="kept")
    )
    session.flush()
    logger.info("admin.contribution_restored id=%s actor=%s", contribution_id, actor_id)
    return AdminContribRestored(id=contribution_id)
