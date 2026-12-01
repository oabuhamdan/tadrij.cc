"""GET /api/landing/stats (spec feature 1 `landing-page`): platform stats for the hero."""

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.core.app_factory import create_app
from tests.conftest import make_settings, with_csrf
from tests.test_roadmaps import _count_statements, _insert_path, _insert_topic

SEEDED = {"live_paths": 3, "stops": 18, "trainers": 3}


def test_signed_out_visitor_gets_the_seeded_counts_uncached(client: TestClient) -> None:
    """3 live paths, 18 stops (9+5+4), 3 trainers; coming-soon mobile adds nothing."""
    response = client.get("/api/landing/stats")
    assert response.status_code == 200
    assert response.json() == SEEDED
    assert response.headers["cache-control"] == "no-store"


def test_the_openapi_schema_has_exactly_the_three_fields() -> None:
    """The documented response has `live_paths`, `stops`, `trainers` and nothing else."""
    schema = create_app(make_settings()).openapi()["components"]["schemas"]["LandingStats"]
    assert set(schema["properties"]) == {"live_paths", "stops", "trainers"}


def test_draft_and_coming_soon_paths_with_stops_do_not_count(
    client: TestClient, db_session: Session
) -> None:
    for status in ("draft", "coming_soon"):
        _insert_path(db_session, slug=f"hidden-{status.replace(chr(95), chr(45))}", status=status)
        _insert_topic(db_session, f"hidden-{status.replace(chr(95), chr(45))}", slug="stop")
    assert client.get("/api/landing/stats").json() == SEEDED


def test_fork_and_milestone_topics_do_not_count_as_stops(
    client: TestClient, db_session: Session
) -> None:
    _insert_topic(db_session, "web-development", slug="a-fork", kind="fork")
    _insert_topic(db_session, "web-development", slug="a-milestone", kind="milestone", step=51)
    assert client.get("/api/landing/stats").json()["stops"] == 18


def test_a_second_live_path_of_the_same_trainer_counts_one_trainer(
    client: TestClient, db_session: Session
) -> None:
    _insert_path(db_session, slug="another-live")
    _insert_topic(db_session, "another-live", slug="stop")
    assert client.get("/api/landing/stats").json() == {
        "live_paths": 4,
        "stops": 19,
        "trainers": 3,
    }


def test_the_statement_count_is_at_most_three_however_many_paths_exist(
    client: TestClient, db_session: Session, engine: Engine
) -> None:
    for n in range(5):
        _insert_path(db_session, slug=f"extra-{n}")
        _insert_topic(db_session, f"extra-{n}", slug="stop")
    with _count_statements(engine) as statements:
        assert client.get("/api/landing/stats").status_code == 200
    assert len(statements) <= 3


def test_post_without_csrf_is_403_and_with_csrf_is_405(client: TestClient) -> None:
    assert client.post("/api/landing/stats").json()["code"] == "csrf_failed"
    response = with_csrf(client).post("/api/landing/stats")
    assert response.status_code == 405
    assert response.json()["code"] == "method_not_allowed"
