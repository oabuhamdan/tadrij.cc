"""`GET /api/me/roadmap`: the path the student's page opens (spec feature `my-map`)."""

from datetime import timedelta

from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from app.onboarding.models import PathTarget
from app.roadmaps.models import Path
from tests.conftest import AppFactory, client_for, with_csrf
from tests.test_courses import _count_statements
from tests.test_my_roadmap import NOT_SIGNED_IN, _new_student
from tests.test_roadmaps import _insert_path

URL = "/api/me/roadmap"


def _first_live_slug(db_session: Session) -> str:
    return db_session.scalars(
        select(Path.slug)
        .where(Path.status == "live")
        .order_by(Path.display_order, Path.slug)
        .limit(1)
    ).one()


def test_the_latest_saved_target_decides_and_unlive_paths_are_skipped(
    app_factory: AppFactory, db_session: Session
) -> None:
    student = _new_student(app_factory)
    older = _insert_path(db_session, slug="older-path")
    newer = _insert_path(db_session, slug="newer-path")
    for slug in ("older-path", "newer-path"):
        assert student.put(f"/api/me/paths/{slug}/target", json={"depth": "mastery"}).is_success
    base = db_session.scalars(select(PathTarget.updated_at).limit(1)).one()
    for offset, path in ((1, older), (2, newer)):
        db_session.execute(
            update(PathTarget)
            .where(PathTarget.path_id == path.id)
            .values(updated_at=base + timedelta(minutes=offset))
        )
    assert student.get(URL).json() == {"slug": "newer-path"}
    newer.status = "coming_soon"
    db_session.flush()
    assert student.get(URL).json() == {"slug": "older-path"}


def test_without_a_target_the_first_live_path_and_without_paths_null(
    app_factory: AppFactory, db_session: Session
) -> None:
    student = _new_student(app_factory)
    assert student.get(URL).json() == {"slug": _first_live_slug(db_session)}
    db_session.execute(update(Path).values(status="coming_soon"))
    assert student.get(URL).json() == {"slug": None}


def test_signed_out_is_401(app_factory: AppFactory) -> None:
    visitor = with_csrf(client_for(app_factory()))
    response = visitor.get(URL)
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_the_answer_has_only_the_slug(app_factory: AppFactory) -> None:
    student = _new_student(app_factory)
    assert set(student.get(URL).json()) == {"slug"}


def test_the_read_runs_a_fixed_number_of_statements(
    app_factory: AppFactory, db_session: Session, engine: Engine
) -> None:
    student = _new_student(app_factory)
    for slug in ("count-a", "count-b", "count-c"):
        _insert_path(db_session, slug=slug)
    assert student.put("/api/me/paths/count-a/target", json={"depth": "mastery"}).is_success
    with _count_statements(engine) as one_target:
        assert student.get(URL).status_code == 200
    for slug in ("count-b", "count-c"):
        assert student.put(f"/api/me/paths/{slug}/target", json={"depth": "mastery"}).is_success
    with _count_statements(engine) as several:
        assert student.get(URL).status_code == 200
    assert len(several) == len(one_target)
