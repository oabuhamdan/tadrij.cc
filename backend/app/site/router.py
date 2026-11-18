"""Shell endpoints: `GET /api/site` and `GET /api/viewer` (both public, read only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.core.access import public
from app.core.db import SessionDep
from app.core.settings import Settings
from app.site import service
from app.site.schemas import SiteInfo, ViewerOut

router = APIRouter(tags=["site"], dependencies=[Depends(public)])

# The same for every visitor and rarely changed, so browsers and proxies may keep it briefly.
SITE_CACHE = "public, max-age=300"


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


@router.get("/site")
def site(response: Response, settings: Annotated[Settings, Depends(_settings)]) -> SiteInfo:
    """What the footer shows about the deployment; cacheable for five minutes."""
    response.headers["Cache-Control"] = SITE_CACHE
    return service.site_info(settings)


@router.get("/viewer")
def viewer(request: Request, session: SessionDep) -> ViewerOut:
    """Who is looking, for the navbar mode and the avatar menu; never cached (API default)."""
    return ViewerOut(viewer=service.current_viewer(request, session))
