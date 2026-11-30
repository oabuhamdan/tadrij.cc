"""Report routes: a learner reports (signed in), an admin lists and resolves; policy per route."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Request

from app.admin_contributions import (
    overview_cards,
    overview_table,
    reports_service,
    reports_submission,
)
from app.admin_contributions.schemas import (
    AdminContribPathCard,
    AdminContribReport,
    AdminContribReportPage,
    AdminContribRestored,
    AdminContribRow,
    ContribReportAck,
    ContribReportForm,
    ContribStatusFilter,
    ReportStateFilter,
)
from app.auth.policies import CurrentAccount, CurrentAccountDep, require_admin
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import Page, PageParams
from app.core.rate_limit import enforce_limit, rate_limit
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["admin-contributions"])

REPORTS_PER_MINUTE = 5
ContributionId = Annotated[int, Path(ge=1, le=2**31 - 1)]
ReportId = Annotated[int, Path(ge=1, le=2**63 - 1)]
AdminContributionId = Annotated[int, Path(ge=1, le=2**63 - 1)]
admin_write = [Depends(require_admin), Depends(rate_limit("admin-write"))]
NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ApiErrorBody, "description": "report_not_found"}
}
MODERATION: dict[int | str, dict[str, Any]] = {
    **NOT_FOUND,
    409: {"model": ApiErrorBody, "description": "report_already_resolved"},
}


@router.post(
    "/community/contributions/{contribution_id}/report",
    status_code=201,
    dependencies=[Depends(rate_limit("report", per_minute=REPORTS_PER_MINUTE))],
    responses={
        404: {"model": ApiErrorBody, "description": "contribution_not_found"},
        409: {"model": ApiErrorBody, "description": "already_reported"},
        429: {"model": ApiErrorBody, "description": "rate_limited"},
    },
)
def report_contribution(
    contribution_id: ContributionId,
    form: ContribReportForm,
    request: Request,
    session: SessionDep,
    account: CurrentAccountDep,
) -> ContribReportAck:
    """Report an accepted contribution of someone else; one report per account.

    Throttled per address (dependency) and per account (here, once signed in), so shared
    addresses do not throttle each other and one account cannot rotate addresses.
    """
    enforce_limit(request, "report-account", str(account.id), REPORTS_PER_MINUTE)
    reports_submission.report_contribution(session, contribution_id, account.id, form.reason)
    return ContribReportAck()


@router.get("/admin/reports", dependencies=[Depends(require_admin)])
def list_reports(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    state: Annotated[ReportStateFilter, Query()] = ReportStateFilter.all,
) -> AdminContribReportPage:
    """Reports open first then newest, with the contribution, its author's name and the reason."""
    return reports_service.list_reports(session, state, page)


@router.post("/admin/reports/{report_id}/hide", dependencies=admin_write, responses=MODERATION)
def hide_report(
    report_id: ReportId,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminContribReport:
    """Hide the contribution and resolve its open reports as hidden."""
    return reports_service.hide(session, report_id, actor.id)


@router.post("/admin/reports/{report_id}/keep", dependencies=admin_write, responses=MODERATION)
def keep_report(
    report_id: ReportId,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminContribReport:
    """Resolve this report as kept; the contribution stays public."""
    return reports_service.keep(session, report_id, actor.id)


@router.post("/admin/reports/{report_id}/reopen", dependencies=admin_write, responses=NOT_FOUND)
def reopen_report(
    report_id: ReportId,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminContribReport:
    """Undo a hide or a keep."""
    return reports_service.reopen(session, report_id, actor.id)


@router.post(
    "/admin/contributions/{contribution_id}/restore",
    dependencies=admin_write,
    responses={404: {"model": ApiErrorBody, "description": "contribution_not_found"}},
)
def restore_contribution(
    contribution_id: AdminContributionId,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminContribRestored:
    """Make a hidden contribution public again."""
    return reports_service.restore(session, contribution_id, actor.id)


@router.get("/admin/contributions/paths", dependencies=[Depends(require_admin)])
def list_contribution_cards(
    session: SessionDep, page: Annotated[PageParams, Depends()]
) -> Page[AdminContribPathCard]:
    """Per live path: accepted, waiting, average days to review, acceptance and slow rows."""
    return overview_cards.list_cards(session, page)


@router.get("/admin/contributions", dependencies=[Depends(require_admin)])
def list_contributions(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    status: Annotated[ContribStatusFilter, Query()] = ContribStatusFilter.all,
    path: Annotated[str | None, Query(min_length=1, max_length=64, pattern=SLUG_PATTERN)] = None,
) -> Page[AdminContribRow]:
    """Contributions of every path, newest first; `path` narrows to one slug (unknown: empty)."""
    return overview_table.list_contributions(session, status, path, page)
