"""Escaping for the three places a value can land in the page: text, attribute, JSON-LD script.

Every dynamic value goes through one of these; nothing is pasted into HTML raw.
"""

import html
import json
from typing import Any

# Characters that could close a script block or an HTML comment, or break a JS string.
_SCRIPT_UNSAFE = {
    ord("<"): "\\u003c",
    ord(">"): "\\u003e",
    ord("&"): "\\u0026",
    0x2028: "\\u2028",
    0x2029: "\\u2029",
}


def escape(value: str) -> str:
    """`value` as HTML text or as a double- or single-quoted attribute value."""
    return html.escape(value, quote=True)


def json_ld(data: dict[str, Any]) -> str:
    """A `<script type="application/ld+json">` block for `data`, safe whatever it contains.

    Built with `json.dumps`; `<`, `>` and `&` become `\\u` escapes, so `</script>` and `<!--`
    can never appear inside the block, and the JSON still parses to the same data.
    """
    body = json.dumps(data, ensure_ascii=False).translate(_SCRIPT_UNSAFE)
    return f'<script type="application/ld+json">{body}</script>'
