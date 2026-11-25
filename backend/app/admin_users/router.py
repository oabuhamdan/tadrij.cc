"""Admin endpoints (A01, A02); every route requires the admin role."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.admin_users import roles_service, users_service
from app.admin_users.schemas import AdminUser, RoleFilter, RolesForm, UserPage
from app.auth.policies import CurrentAccount, require_admin
from app.core.db import SessionDep
from app.core.pagination import PageParams
from app.core.rate_limit import rate_limit

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

SEARCH_MAX = 80


@router.get("/users")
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


AccountId = Annotated[int, Path(ge=1, le=9223372036854775807)]


@router.put("/users/{account_id}/roles", dependencies=[Depends(rate_limit("admin-write"))])
def set_roles(
    account_id: AccountId,
    form: RolesForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminUser:
    """Set the account's trainer and admin roles to the body; 409 when a guard refuses."""
    return roles_service.set_roles(session, actor.id, account_id, form)
