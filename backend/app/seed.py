"""`python -m app.seed`: seed the database in `DATABASE_URL` (idempotent)."""

from app.core.db import make_engine
from app.core.discovery import discover_models
from app.core.seeding import run_seeds
from app.core.settings import get_settings


def main() -> None:
    """Seed every feature, then report which ran."""
    discover_models()
    engine = make_engine(get_settings().database_url)
    try:
        seeded = run_seeds(engine)
    finally:
        engine.dispose()
    print(f"seeded: {', '.join(seeded) or 'nothing yet'}")


if __name__ == "__main__":
    main()
