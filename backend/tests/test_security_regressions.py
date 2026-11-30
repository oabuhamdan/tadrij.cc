"""Regression tests for findings of `docs/security-review.md`, through the HTTP API."""

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.live.models import LiveRegistration, LiveSession
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf


def _slug_of_first_session(db: Session, path_slug: str) -> str:
    return db.scalars(
        select(LiveSession.slug)
        .join(Path, Path.id == LiveSession.path_id)
        .where(Path.slug == path_slug)
        .order_by(LiveSession.slug)
        .limit(1)
    ).one()


def test_live_sessions_of_a_draft_path_are_not_public(
    app_factory: AppFactory, db_session: Session
) -> None:
    """SEC-01: a session of an unpublished path shows nowhere on the public live endpoints."""
    client = with_csrf(client_for(app_factory()))
    slug = _slug_of_first_session(db_session, "web-development")
    window = {"from": "2026-10-01T00:00:00+03:00", "to": "2026-11-30T00:00:00+03:00"}

    def paths_shown() -> set[str]:
        listed = client.get("/api/live/sessions", params={"limit": 100}).json()["items"]
        calendar = client.get("/api/live/calendar", params=window).json()["items"]
        return {item["path"]["slug"] for item in [*listed, *calendar]}

    assert client.get(f"/api/live/sessions/{slug}").status_code == 200
    assert "web-development" in paths_shown()

    db_session.execute(update(Path).where(Path.slug == "web-development").values(status="draft"))
    db_session.commit()  # an error response rolls the session back; keep the update

    assert client.get(f"/api/live/sessions/{slug}").status_code == 404
    assert client.get(f"/api/live/sessions/{slug}/calendar.ics").status_code == 404
    assert "web-development" not in paths_shown()


@pytest.mark.usefixtures("no_seeded_registrations")
def test_a_student_can_still_cancel_a_registration_when_the_path_goes_back_to_draft(
    app_factory: AppFactory, db_session: Session
) -> None:
    """SEC-01 follow-up: only public reads and new registrations are hidden, leaving is not."""
    student = with_csrf(client_for(app_factory()))
    body = {"email": "nour@masar.example", "password": get_settings().demo_account_password}
    assert student.post("/api/auth/sign-in", json=body).status_code == 200
    live = db_session.scalars(select(LiveSession).where(LiveSession.slug == "js-qa")).one()
    registration = "/api/live/sessions/js-qa/registration"
    assert student.put(registration).status_code in (200, 201)

    db_session.execute(update(Path).where(Path.id == live.path_id).values(status="draft"))
    db_session.commit()

    assert student.put(registration).status_code == 404  # no new registration
    assert student.delete(registration).status_code == 204
    left = db_session.scalar(
        select(func.count(LiveRegistration.id)).where(LiveRegistration.session_id == live.id)
    )
    assert left == 0
