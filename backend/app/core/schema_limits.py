"""State a text's real limit in its JSON schema without changing how it is validated.

A text type often validates a generous raw guard first (so a hostile body is cheap to refuse)
and the real limit after trimming, so pydantic emits the guard as `maxLength`. A client that
trusts the schema then sends texts the server would refuse, or none near the real limit. These
helpers overwrite the shown `minLength` and `maxLength` only: validation is untouched, so a
value padded with spaces past the limit still passes the guard and is trimmed.
"""

from collections.abc import Callable
from typing import Any

from pydantic import Field
from pydantic.fields import FieldInfo

JsonSchema = dict[str, Any]


def _show(schema: JsonSchema, minimum: int | None, maximum: int) -> None:
    """Set the limits on a string schema, or on the string branch of a nullable one."""
    for branch in schema.get("anyOf", []):
        if branch.get("type") == "string":
            _show(branch, minimum, maximum)
    if schema.get("type") != "string":
        return
    schema["maxLength"] = maximum
    if minimum is not None:
        schema["minLength"] = minimum


def shown_limits(minimum: int | None, maximum: int) -> FieldInfo:
    """Field metadata for a text or url type: `Annotated[str, ..., shown_limits(1, 120)]`."""
    info: FieldInfo = Field(json_schema_extra=lambda schema: _show(schema, minimum, maximum))
    return info


def model_shown_limits(minimum: int | None, maximum: int) -> Callable[[JsonSchema], None]:
    """For `model_config["json_schema_extra"]` of a model whose every text has these limits."""

    def patch(schema: JsonSchema) -> None:
        for prop in schema.get("properties", {}).values():
            _show(prop, minimum, maximum)

    return patch
