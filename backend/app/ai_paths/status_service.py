"""Set a path's status for a model (spec feature 8 `ai-publish`, ADR 0018).

Going live has one definition, `admin_paths.update_service.update_path` (owner, audience and
hours or 409 `path_incomplete`), so a model and an admin are refused for the same reasons. A
token without `paths:all` reaches only AI-created paths. Every call is audited with the status
before and after; setting the status a path already has writes nothing but is still audited.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin_paths import update_service
from app.admin_paths.schemas import AdminPathUpdateForm
from app.ai_paths import read_service, scopes
from app.ai_paths.auth import AiCaller
from app.ai_paths.edit_schemas import AiPathStatusBody, AiPathStatusOut
from app.path_editor.lookup import lock_path
from app.roadmaps.models import Path


def set_path_status(
    session: Session, caller: AiCaller, slug: str, body: AiPathStatusBody
) -> AiPathStatusOut:
    """Make the path draft, coming soon or live; the answer says what it lacks to go live."""
    path_id = scopes.reach_for_write(session, caller, "set_path_status", slug)
    lock_path(session, path_id)  # so `previous` and the audit `before` are not stale
    previous = session.scalars(select(Path.status).where(Path.id == path_id)).one()

    def work() -> None:
        if previous == body.status:
            return
        form = AdminPathUpdateForm(status=body.status)
        update_service.update_path(session, slug, form, caller.admin_account_id)

    scopes.audited_write(session, caller, "set_path_status", path_id, body.status, work)
    header = read_service.path_header(session, path_id)
    return AiPathStatusOut(
        slug=header.slug,
        status=header.status,
        previous_status=previous,
        go_live=header.go_live,
    )
