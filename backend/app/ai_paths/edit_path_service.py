"""Change a path's own fields and links for a model (spec feature 6 `ai-edit-path`, ADR 0018).

The rules are the admin screen's (`admin_paths.update_service`) and the editor's
(`path_editor.links_service`), so a model and a person are refused for the same reasons with
the same codes. Every call is within the token's reach and audited by `audited_write`: the
target is the names of the changed fields.
"""

from sqlalchemy.orm import Session

from app.admin_paths import update_service
from app.admin_paths.schemas import AdminPathUpdateForm
from app.ai_paths import audit, read_service, scopes
from app.ai_paths.auth import AiCaller
from app.ai_paths.edit_schemas import AiPathUpdateBody
from app.ai_paths.read_schemas import AiPathHeader
from app.core.errors import ApiError
from app.path_editor.links_schemas import PathLinksBody, PathLinksOut
from app.path_editor.links_service import replace_links
from app.path_editor.lookup import lock_path


def _reach(session: Session, caller: AiCaller, tool: audit.Tool, slug: str) -> int:
    """The path id when the token reaches `slug`; an out-of-reach write is audited `rejected`."""
    try:
        return scopes.reach(session, caller, slug)
    except ApiError:
        audit.record_call(session, caller.token_id, tool, "rejected")
        raise


def update_path(
    session: Session, caller: AiCaller, slug: str, body: AiPathUpdateBody
) -> AiPathHeader:
    """Apply the sent fields through the admin update; status is never among them."""
    path_id = _reach(session, caller, "update_path", slug)
    form = AdminPathUpdateForm.model_validate(body.model_dump(exclude_unset=True))
    scopes.audited_write(
        session,
        caller,
        "update_path",
        path_id,
        ",".join(sorted(body.model_fields_set)),
        lambda: update_service.update_path(session, slug, form, caller.admin_account_id),
    )
    return read_service.path_header(session, path_id)


def set_path_links(
    session: Session, caller: AiCaller, slug: str, body: PathLinksBody
) -> PathLinksOut:
    """Replace all of the path's links with `body.links` (0..10), in order."""
    path_id = _reach(session, caller, "set_path_links", slug)

    def work() -> PathLinksOut:
        lock_path(session, path_id)
        return PathLinksOut(links=replace_links(session, path_id, body.links))

    return scopes.audited_write(session, caller, "set_path_links", path_id, "links", work)
