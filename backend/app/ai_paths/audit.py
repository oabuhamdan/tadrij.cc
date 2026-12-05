"""The call audit (ADR 0017): one `ai_path_call` row per model call, ids and outcome only."""

import logging
from typing import Literal

from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall
from app.core import clock

logger = logging.getLogger("tadrij.ai")

Tool = Literal["list_fields", "create_path"]
Outcome = Literal["created", "listed", "rejected", "disabled"]


def record_call(
    session: Session, token_id: int, tool: Tool, outcome: Outcome, path_id: int | None = None
) -> None:
    """Write the audit row and commit it at once, so a call that then fails with an error
    response is still on record. The caller rolls back any failed work first: this commits
    whatever is pending on `session`. Logs ids only (no prompt, model name or address)."""
    session.add(
        AiPathCall(
            token_id=token_id, path_id=path_id, tool=tool, outcome=outcome, created_at=clock.now()
        )
    )
    session.commit()
    logger.info("ai.call token=%s tool=%s path=%s outcome=%s", token_id, tool, path_id, outcome)
