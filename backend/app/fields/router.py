"""Field routes: `GET /api/fields` (public) and the admin routes under `/api/admin/fields`."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Response, status

from app.auth.policies import CurrentAccount, require_admin
from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import Page, PageParams
from app.core.rate_limit import rate_limit
from app.fields import service
from app.fields.schemas import (
    AdminFieldRow,
    FieldCreateForm,
    FieldRow,
    FieldUpdateForm,
)

router = APIRouter(tags=["fields"])

FieldSlug = Annotated[str, Path(max_length=256)]  # a malformed slug is 404, checked in the service
admin_write = [Depends(require_admin), Depends(rate_limit("admin-write"))]
NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ApiErrorBody, "description": "field_not_found"}
}
DELETE_ERRORS: dict[int | str, dict[str, Any]] = {
    **NOT_FOUND,
    409: {"model": ApiErrorBody, "description": "field_in_use"},
}


@router.get("/fields", dependencies=[Depends(public)])
def list_fields(session: SessionDep, page: Annotated[PageParams, Depends()]) -> Page[FieldRow]:
    """The fields in display order with the number of their live and coming-soon paths."""
    return service.list_fields(session, page)


@router.get("/admin/fields", dependencies=[Depends(require_admin)])
def list_admin_fields(
    session: SessionDep, page: Annotated[PageParams, Depends()]
) -> Page[AdminFieldRow]:
    """Every field with its trainer and draft-path counts."""
    return service.list_admin_fields(session, page)


@router.post("/admin/fields", dependencies=admin_write, status_code=status.HTTP_201_CREATED)
def create_field(
    form: FieldCreateForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminFieldRow:
    """Add a field after the others."""
    return service.create_field(session, form, actor.id)


@router.patch("/admin/fields/{slug}", dependencies=admin_write, responses=NOT_FOUND)
def update_field(
    slug: FieldSlug,
    form: FieldUpdateForm,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> AdminFieldRow:
    """Rename a field or move it in the order."""
    return service.update_field(session, slug, form, actor.id)


@router.delete(
    "/admin/fields/{slug}",
    dependencies=admin_write,
    status_code=status.HTTP_204_NO_CONTENT,
    responses=DELETE_ERRORS,
)
def delete_field(
    slug: FieldSlug,
    session: SessionDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> Response:
    """Delete a field that no path or trainer uses."""
    service.delete_field(session, slug, actor.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
