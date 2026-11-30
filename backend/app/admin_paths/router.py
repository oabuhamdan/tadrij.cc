"""Admin routes for paths and owners; every route is admin-only (A03)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, status

from app.admin_paths import service, update_service
from app.admin_paths.schemas import (
    AdminPathCreateForm,
    AdminPathRow,
    AdminPathTrainerOption,
    AdminPathUpdateForm,
)
from app.auth.policies import CurrentAccount, require_admin
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import Page, PageParams
from app.core.rate_limit import rate_limit

router = APIRouter(tags=["admin-paths"])

PathSlug = Annotated[str, Path(max_length=256)]  # a malformed slug is 404, checked in the service
admin_write = [Depends(require_admin), Depends(rate_limit("admin-write"))]
UPDATE_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ApiErrorBody, "description": "path_not_found or trainer_not_found"},
    409: {"model": ApiErrorBody, "description": "path_incomplete"},
}


@router.get("/admin/paths", dependencies=[Depends(require_admin)])
def list_paths(session: SessionDep, page: Annotated[PageParams, Depends()]) -> Page[AdminPathRow]:
    """Every path in catalogue order with owner, backup owner, review state and counts."""
    return service.list_paths(session, page)


@router.get("/admin/paths/owner-options", dependencies=[Depends(require_admin)])
def list_owner_options(
    session: SessionDep, page: Annotated[PageParams, Depends()]
) -> Page[AdminPathTrainerOption]:
    """The trainer profiles an owner or backup owner can be chosen from."""
    return service.list_owner_options(session, page)


@router.post("/admin/paths", dependencies=admin_write, status_code=status.HTTP_201_CREATED)
def create_path(
    form: AdminPathCreateForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminPathRow:
    """Start a draft path; it is not public until it is made live."""
    return service.create_path(session, form, actor.id)


@router.patch("/admin/paths/{slug}", dependencies=admin_write, responses=UPDATE_ERRORS)
def update_path(
    slug: PathSlug,
    form: AdminPathUpdateForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminPathRow:
    """Change owner, backup owner, status, audience, hours or record a review."""
    return update_service.update_path(session, slug, form, actor.id)
