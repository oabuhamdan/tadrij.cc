"""Admin endpoints (A01, A02); every route requires the admin role."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.admin_users import users_service
from app.admin_users.schemas import RoleFilter, UserPage
from app.auth.policies import require_admin
from app.core.db import SessionDep
from app.core.pagination import PageParams

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

SEARCH_MAX = 80


@router.get("/users")
def list_users(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    q: Annotated[str | None, Query(max_length=SEARCH_MAX, description="Name or email")] = None,
    role: RoleFilter = RoleFilter.all,
) -> UserPage:
    """Accounts newest first with their roles and owned paths, plus the pill counts."""
    text = q.strip() if q else None
    query = users_service.UserQuery(q=text or None, role=role, page=page)
    return users_service.list_users(session, query)
