"""The editor's path picker: the paths an account owns."""

from sqlalchemy.orm import Session

from app.core.i18n import Localized
from app.core.pagination import Page
from app.path_editor.schemas import EditorOwnedPath
from app.roadmaps import ownership


def owned_paths_page(
    session: Session, account_id: int, limit: int, offset: int
) -> Page[EditorOwnedPath]:
    """One page of the account's paths in catalogue order."""
    paths = ownership.owned_paths(session, account_id, limit=limit, offset=offset)
    items = [
        EditorOwnedPath(
            slug=path.slug,
            title=Localized(ar=path.title_ar, en=path.title_en),
            status=path.status,
        )
        for path in paths
    ]
    total = ownership.count_owned_paths(session, account_id)
    return Page(items=items, total=total, limit=limit, offset=offset)
