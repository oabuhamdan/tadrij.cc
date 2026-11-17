"""Run the discovered seeds, each in its own transaction (`python -m app.seed`)."""

from sqlalchemy import Connection, Engine
from sqlalchemy.orm import Session

from app.core.discovery import SeedStep, discover_seeds


def run_seeds(bind: Engine | Connection, steps: list[SeedStep] | None = None) -> list[str]:
    """Run every seed in order, one transaction each; returns the features seeded.

    Bound to a connection that is already in a transaction (tests), each seed runs in a
    savepoint instead. Seeds upsert on natural keys, so running twice changes nothing.
    """
    ordered = discover_seeds() if steps is None else steps
    for step in ordered:
        with Session(bind, join_transaction_mode="create_savepoint") as session, session.begin():
            step.run(session)
    return [step.feature for step in ordered]
