"""The AI path creation switch (ADR 0017): off by default, read on every call, no cache."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathSetting
from app.ai_paths.schemas import SettingOut
from app.auth.models import Account
from app.core import clock

logger = logging.getLogger("tadrij.admin")

SETTING_ID = 1


def _row(session: Session, *, lock: bool = False) -> AiPathSetting:
    statement = select(AiPathSetting).where(AiPathSetting.id == SETTING_ID)
    row = session.scalar(statement.with_for_update() if lock else statement)
    if row is None:  # the migration inserts it; a missing row is a broken database
        raise RuntimeError("ai_path_setting row is missing")
    return row


def is_enabled(session: Session) -> bool:
    """Whether a model may create paths right now; reads the row each call."""
    return _row(session).enabled


def _view(session: Session, row: AiPathSetting, public_base_url: str) -> SettingOut:
    actor = row.updated_by_account_id
    name = (
        session.scalar(select(Account.display_name).where(Account.id == actor)) if actor else None
    )
    base = public_base_url.rstrip("/")
    return SettingOut(
        enabled=row.enabled,
        updated_at=row.updated_at,
        updated_by=name,
        mcp_url=f"{base}/api/mcp",
        api_url=f"{base}/api/ai",
        scope="paths:create",
    )


def get_setting(session: Session, public_base_url: str) -> SettingOut:
    """The switch as the admin page shows it."""
    return _view(session, _row(session), public_base_url)


def set_enabled(session: Session, enabled: bool, actor_id: int, public_base_url: str) -> SettingOut:
    """Flip the switch; an unchanged value writes and logs nothing (ids only in the log)."""
    row = _row(session, lock=True)
    if row.enabled != enabled:
        row.enabled = enabled
        row.updated_at = clock.now()
        row.updated_by_account_id = actor_id
        session.flush()
        logger.info("admin.ai_paths_changed enabled=%s actor=%s", str(enabled).lower(), actor_id)
    return _view(session, row, public_base_url)
