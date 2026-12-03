"""Section routes: the public list and the admin list and switch."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Response

from app.auth.policies import CurrentAccount, require_admin
from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.rate_limit import rate_limit
from app.site_sections import service
from app.site_sections.schemas import (
    AdminSection,
    AdminSections,
    PublicSections,
    VisibleForm,
)

router = APIRouter(tags=["site-sections"])

admin_write = [Depends(require_admin), Depends(rate_limit("admin-write"))]
KeyParam = Annotated[str, Path(max_length=32)]  # an unknown key is 404, checked in the service
SET_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ApiErrorBody, "description": "section_not_found"},
    409: {"model": ApiErrorBody, "description": "section_locked"},
}


@router.get("/site/sections", dependencies=[Depends(public)])
def public_sections(session: SessionDep, response: Response) -> PublicSections:
    """Effective visibility of the seven sections and the visible menu order; never cached."""
    response.headers["Cache-Control"] = "no-store"
    return service.public_view(session)


@router.get("/admin/site-sections", dependencies=[Depends(require_admin)])
def admin_sections(session: SessionDep) -> AdminSections:
    """Every section with its own flag, effective state and last change."""
    return AdminSections(items=service.admin_list(session))


@router.put("/admin/site-sections/{key}", dependencies=admin_write, responses=SET_ERRORS)
def set_visible(
    key: KeyParam,
    form: VisibleForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminSection:
    """Show or hide one section; Roadmaps cannot be hidden."""
    return service.set_visible(session, key, form.visible, actor.id)
