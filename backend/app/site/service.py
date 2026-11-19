"""Shell rules: what the deployment tells the public, and who is looking."""

from fastapi import Request
from sqlalchemy.orm import Session

from app.auth.service import viewer_for
from app.core.settings import Settings
from app.site.schemas import SiteInfo, Viewer


def site_info(settings: Settings) -> SiteInfo:
    """The public facts of this deployment: only the contact address (`CONTACT_EMAIL`)."""
    return SiteInfo(contact_email=settings.contact_email)


def current_viewer(request: Request, session: Session) -> Viewer | None:
    """Who is looking: `None` for a visitor; item 3 (`auth`) resolves the session cookie."""
    return viewer_for(request, session)
