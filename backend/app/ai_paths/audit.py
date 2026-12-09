"""The call audit (ADR 0017, 0018): one `ai_path_call` row per model call, ids and words only."""

import logging
from typing import Literal

from sqlalchemy.orm import Session

from app.ai_paths.models import AiPathCall
from app.core import clock

logger = logging.getLogger("tadrij.ai")

# The action is the tool name. Kept in step with `models.CALL_TOOLS` and the database check.
Tool = Literal[
    "list_fields",
    "list_owners",
    "list_paths",
    "get_path",
    "create_path",
    "update_path",
    "set_path_links",
    "create_topic",
    "update_topic",
    "delete_topic",
    "put_level",
    "delete_level",
    "put_position",
    "create_resource",
    "replace_resource",
    "delete_resource",
    "set_path_status",
]
Outcome = Literal["created", "listed", "changed", "rejected", "denied", "disabled"]
PathStatus = Literal["draft", "coming_soon", "live"]


def record_call(
    session: Session,
    token_id: int,
    tool: Tool,
    outcome: Outcome,
    path_id: int | None = None,
    status_before: PathStatus | None = None,
    status_after: PathStatus | None = None,
    target: str | None = None,
) -> None:
    """Write the audit row and commit it at once, so a call that then fails with an error
    response is still on record. The caller rolls back any failed work first: this commits
    whatever is pending on `session`. `target` is a slug, depth, id or field names, never a
    text a user typed. Logs ids only (no prompt, model name or address)."""
    session.add(
        AiPathCall(
            token_id=token_id,
            path_id=path_id,
            tool=tool,
            outcome=outcome,
            status_before=status_before,
            status_after=status_after,
            target=target[:120] if target else None,
            created_at=clock.now(),
        )
    )
    session.commit()
    logger.info("ai.call token=%s tool=%s path=%s outcome=%s", token_id, tool, path_id, outcome)
