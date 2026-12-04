"""`python -m app.starter_paths`: add the starter paths to the database in `DATABASE_URL`."""

from sqlalchemy.orm import Session

from app.core.db import make_engine
from app.core.discovery import discover_models
from app.core.settings import get_settings
from app.starter_paths.importer import import_starter_paths


def main() -> None:
    """Import the starter paths in one transaction and print their slugs."""
    discover_models()
    engine = make_engine(get_settings().database_url)
    try:
        with Session(engine) as session, session.begin():
            slugs = import_starter_paths(session)
    finally:
        engine.dispose()
    print(f"imported: {', '.join(slugs)}")


if __name__ == "__main__":
    main()
