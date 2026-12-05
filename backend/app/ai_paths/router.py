"""AI path creation routes: the admin switch (tokens, calls and the model-facing routes follow)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.ai_paths import settings_service
from app.ai_paths.schemas import SettingForm, SettingOut
from app.auth.policies import CurrentAccount, require_admin
from app.core.db import SessionDep
from app.core.rate_limit import rate_limit
from app.core.settings import Settings

router = APIRouter(tags=["ai-paths"])


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


SettingsDep = Annotated[Settings, Depends(_settings)]


@router.get("/admin/ai-paths/setting", dependencies=[Depends(require_admin)])
def get_setting(session: SessionDep, settings: SettingsDep) -> SettingOut:
    """The switch, its last change and the MCP and REST addresses."""
    return settings_service.get_setting(session, settings.public_base_url)


@router.put(
    "/admin/ai-paths/setting",
    dependencies=[Depends(require_admin), Depends(rate_limit("admin-write"))],
)
def put_setting(
    form: SettingForm,
    session: SessionDep,
    settings: SettingsDep,
    actor: Annotated[CurrentAccount, Depends(require_admin)],
) -> SettingOut:
    """Turn AI path creation on or off; logged by admin id when it changes."""
    return settings_service.set_enabled(session, form.enabled, actor.id, settings.public_base_url)
