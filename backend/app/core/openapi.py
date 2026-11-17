"""`python -m app.core.openapi [OUT]`: write the OpenAPI document without a server (gen-api)."""

import json
import sys
from pathlib import Path

from app.core.app_factory import create_app
from app.core.settings import Settings


def openapi_document() -> str:
    """The API's OpenAPI document as stable, sorted JSON."""
    app = create_app(Settings(masar_env="development"))
    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> None:
    """Write the document to the path given, or to stdout."""
    document = openapi_document()
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(document, encoding="utf-8")
    else:
        sys.stdout.write(document)


if __name__ == "__main__":
    main()
