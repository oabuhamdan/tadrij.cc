"""Admin endpoints (A01, A02) and invitation acceptance; each route names its own policy."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.admin_users import invitations_service, overview_service, roles_service, users_service
from app.admin_users.schemas import (
    Accepted,
    AcceptForm,
    AdminUser,
    InvitationSent,
    InviteForm,
    Overview,
    OverviewDays,
    ProfileOption,
    RoleFilter,
    RolesForm,
    UserPage,
)
from app.auth.policies import CurrentAccount, CurrentAccountDep, require_admin
from app.contact.mailer import Mailer, mailer_for
from app.core import clock
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import Page, PageParams
from app.core.rate_limit import rate_limit
from app.core.settings import Settings

router = APIRouter(tags=["admin"])
admin_only = [Depends(require_admin)]

SEARCH_MAX = 80


@router.get("/admin/users", dependencies=admin_only)
def list_users(
    session: SessionDep,
    viewer: Annotated[CurrentAccount, Depends(require_admin)],
    page: Annotated[PageParams, Depends()],
    q: Annotated[str | None, Query(max_length=SEARCH_MAX, description="Name or email")] = None,
    role: RoleFilter = RoleFilter.all,
) -> UserPage:
    """Accounts newest first with their roles and owned paths, plus the pill counts."""
    text = q.strip() if q else None
    query = users_service.UserQuery(q=text or None, role=role, page=page)
    return users_service.list_users(session, viewer.id, query)


@router.get("/admin/overview", dependencies=admin_only)
def get_overview(
    session: SessionDep,
    days: Annotated[OverviewDays, Query(description="Window length in days")] = OverviewDays.month,
) -> Overview:
    """Platform statistics for the last `days` days (A01); no account names or emails."""
    return overview_service.overview(session, int(days), clock.now(), clock.zone())


AccountId = Annotated[int, Path(ge=1, le=9223372036854775807)]


@router.put(
    "/admin/users/{account_id}/roles",
    dependencies=[*admin_only, Depends(rate_limit("admin-write"))],
)
def set_roles(
    account_id: AccountId,
    form: RolesForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminUser:
    """Set the account's trainer and admin roles to the body; 409 when a guard refuses."""
    return roles_service.set_roles(session, actor.id, account_id, form)


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _mailer(request: Request) -> Mailer:
    """The app's mailer, built on first use and kept on `app.state` like the contact feature."""
    state = request.app.state
    if not hasattr(state, "mailer"):
        state.mailer = mailer_for(state.settings)
    mailer: Mailer = state.mailer
    return mailer


@router.post(
    "/admin/trainer-invitations",
    status_code=201,
    dependencies=[*admin_only, Depends(rate_limit("admin-invite", per_minute=10))],
    responses={
        404: {"model": ApiErrorBody, "description": "trainer_not_found"},
        409: {"model": ApiErrorBody, "description": "already_trainer, trainer_profile_taken"},
        503: {"model": ApiErrorBody, "description": "mail_unavailable"},
    },
)
def invite_trainer(
    form: InviteForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
    settings: Annotated[Settings, Depends(_settings)],
    mailer: Annotated[Mailer, Depends(_mailer)],
) -> InvitationSent:
    """Email a single-use link that makes the person a trainer; the token is never returned."""
    return invitations_service.invite(session, actor, form, mailer, settings)


@router.get("/admin/trainer-profiles", dependencies=admin_only)
def list_trainer_profiles(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
) -> Page[ProfileOption]:
    """Trainer profiles no account runs yet, for the invite form."""
    return invitations_service.unlinked_profiles(session, page)


@router.post(
    "/trainer-invitations/accept",
    dependencies=[Depends(rate_limit("invite-accept", per_minute=10))],
    responses={
        403: {"model": ApiErrorBody, "description": "invitation_wrong_account"},
        404: {"model": ApiErrorBody, "description": "invitation_not_found"},
        410: {"model": ApiErrorBody, "description": "invitation_expired"},
    },
)
def accept_invitation(
    form: AcceptForm, session: SessionDep, account: CurrentAccountDep
) -> Accepted:
    """Accept the invitation as the signed-in invitee: grants the trainer role, once."""
    return invitations_service.accept(session, account, form.token)
