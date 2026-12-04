"""Shell rules: what the deployment tells the public, and who is looking."""

from fastapi import Request
from sqlalchemy.orm import Session

from app.auth.service import viewer_for
from app.core.i18n import Localized
from app.core.settings import Settings
from app.site.schemas import BrandInfo, SiteInfo, Viewer


def site_info(settings: Settings) -> SiteInfo:
    """The public facts of this deployment: contact address, brand, public origin, legal state."""
    return SiteInfo(
        contact_email=settings.contact_email,
        brand=BrandInfo(
            name=Localized(ar=settings.brand_name_ar, en=settings.brand_name_en),
            tagline=Localized(ar=settings.brand_tagline_ar, en=settings.brand_tagline_en),
            mark=settings.brand_mark,
        ),
        public_base_url=settings.public_base_url,
        legal_reviewed=settings.legal_reviewed,
        google_sign_in=settings.google_sign_in_enabled,
        ga_measurement_id=settings.ga_measurement_id,
    )


def current_viewer(request: Request, session: Session) -> Viewer | None:
    """Who is looking: `None` for a visitor; item 3 (`auth`) resolves the session cookie."""
    return viewer_for(request, session)
