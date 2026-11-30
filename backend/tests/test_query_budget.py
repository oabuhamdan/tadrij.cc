"""Query budget: a list endpoint issues the same SQL statements for few rows and for many (no N+1).

Prod-audit feature `load-a11y`. The courses list has its own budget test in `test_courses.py`.
"""

import itertools
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from tests.test_courses import _count_statements
from tests.test_live import _new_session
from tests.test_roadmaps import _insert_path
from tests.test_trainers import _new_trainer

_unique = itertools.count(1)

Grow = Callable[[Session, int], None]


def _grow_paths(db: Session, rows: int) -> None:
    for _ in range(rows):
        _insert_path(db, slug=f"budget-path-{next(_unique)}")


def _grow_trainers(db: Session, rows: int) -> None:
    for _ in range(rows):
        _new_trainer(db, slug=f"budget-trainer-{next(_unique)}")


def _grow_live_sessions(db: Session, rows: int) -> None:
    for _ in range(rows):
        _new_session(db, slug=f"budget-live-{next(_unique)}")


@pytest.mark.parametrize(
    ("url", "grow"),
    [
        ("/api/paths?limit=100", _grow_paths),
        ("/api/onboarding/goals?limit=50", _grow_paths),
        ("/api/trainers?limit=100", _grow_trainers),
        ("/api/live/sessions?limit=100", _grow_live_sessions),
    ],
)
def test_a_list_issues_the_same_statements_for_one_row_and_many(
    client: TestClient, db_session: Session, engine: Engine, url: str, grow: Grow
) -> None:
    grow(db_session, 1)
    with _count_statements(engine) as few:
        before = len(client.get(url).json()["items"])
    grow(db_session, 5)
    with _count_statements(engine) as many:
        after = len(client.get(url).json()["items"])
    assert after == before + 5
    assert len(many) == len(few)
