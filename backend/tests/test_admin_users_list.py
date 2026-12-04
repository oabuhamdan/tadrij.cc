"""GET /api/admin/users (spec feature 1 `users-list`): directory, filters, counts and access."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, select, update
from sqlalchemy.orm import Session

from app.auth.models import Account
from app.core.models import RateLimitCounter
from app.core.seeding import run_seeds
from app.core.settings import get_settings
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for

URL = "/api/admin/users"
NEWEST_FIRST = ["khaled", "ahmad", "nour", "omar", "sara", "layla", "muna"]
PASSWORD_BUCKETS = ("sign-in", "sign-in-email")


def _clear_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(PASSWORD_BUCKETS))
        )


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Sign-in counters commit on their own connection; clear them around each test."""
    _clear_buckets(engine)
    yield None
    _clear_buckets(engine)


def _sign_in(client: TestClient, who: str) -> TestClient:
    response = client.post(
        "/api/auth/sign-in",
        json={"email": f"{who}@tadrij.example", "password": get_settings().demo_account_password},
        headers={"X-CSRF-Token": client.get("/api/csrf").json()["token"]},
    )
    assert response.status_code == 200, response.text
    return client


@pytest.fixture
def admin(client: TestClient) -> TestClient:
    return _sign_in(client, "muna")


def _names(client: TestClient, query: str = "") -> list[str]:
    body = client.get(f"{URL}{query}").json()
    return [item["email"].split("@")[0] for item in body["items"]]


def test_the_directory_lists_the_seven_accounts_newest_first(admin: TestClient) -> None:
    body = admin.get(URL).json()
    assert body["total"] == 7
    assert [item["email"].split("@")[0] for item in body["items"]] == NEWEST_FIRST
    by_name = {item["email"].split("@")[0]: item for item in body["items"]}
    assert by_name["layla"]["roles"] == ["trainer", "owner"]
    assert by_name["layla"]["paths"] == [
        {"slug": "web-development", "title": {"ar": "تطوير الويب", "en": "Web Development"}}
    ]
    assert by_name["sara"]["roles"] == ["trainer", "owner"]
    assert [p["slug"] for p in by_name["sara"]["paths"]] == ["data-analysis"]
    assert by_name["omar"]["roles"] == ["trainer"] and by_name["omar"]["paths"] == []
    assert by_name["muna"]["roles"] == ["admin"]
    assert by_name["nour"]["roles"] == ["student"] and by_name["ahmad"]["roles"] == ["student"]
    assert set(by_name["muna"]) == {
        "id",
        "display_name",
        "email",
        "roles",
        "paths",
        "created_at",
        "is_self",
    }
    assert by_name["muna"]["created_at"] == "2026-02-01T07:00:00Z"


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("?role=trainer", {"layla", "sara", "omar", "khaled"}),
        ("?role=owner", {"layla", "sara"}),
        ("?role=admin", {"muna"}),
        ("?role=student", {"nour", "ahmad"}),
    ],
)
def test_the_role_filter_narrows_the_list_and_total(
    admin: TestClient, query: str, expected: set[str]
) -> None:
    body = admin.get(f"{URL}{query}").json()
    assert {i["email"].split("@")[0] for i in body["items"]} == expected
    assert body["total"] == len(expected)


def test_counts_do_not_depend_on_search_or_role(admin: TestClient) -> None:
    expected = {"all": 7, "student": 2, "trainer": 4, "owner": 2, "admin": 1}
    for query in ("", "?q=nour", "?role=admin", "?role=owner&q=zzz"):
        assert admin.get(f"{URL}{query}").json()["counts"] == expected


def test_search_is_case_insensitive_over_name_and_email(admin: TestClient) -> None:
    assert _names(admin, "?q=NOUR") == ["nour"]
    assert _names(admin, "?q=nour@tadrij") == ["nour"]
    assert _names(admin, "?q=ليلى") == ["layla"]


def test_search_treats_wildcards_literally_and_blank_as_none(admin: TestClient) -> None:
    assert _names(admin, "?q=%25") == []
    assert _names(admin, "?q=_") == []
    assert _names(admin, "?q=%5C") == []
    assert _names(admin, "?q=") == NEWEST_FIRST
    assert _names(admin, "?q=%20%20") == NEWEST_FIRST


def test_search_length_limit_is_80(admin: TestClient) -> None:
    assert admin.get(f"{URL}?q={'a' * 80}").status_code == 200
    assert admin.get(f"{URL}?q={'a' * 81}").status_code == 422


@pytest.mark.parametrize("query", ["?limit=0", "?limit=101", "?offset=10001", "?role=bad"])
def test_bad_parameters_are_422(admin: TestClient, query: str) -> None:
    assert admin.get(f"{URL}{query}").status_code == 422


def test_paging_returns_the_window_and_total(admin: TestClient) -> None:
    body = admin.get(f"{URL}?limit=2&offset=2").json()
    assert [i["email"].split("@")[0] for i in body["items"]] == ["nour", "omar"]
    assert (body["total"], body["limit"], body["offset"]) == (7, 2, 2)


def test_query_count_is_fixed(admin: TestClient, db_session: Session) -> None:
    def count_for(query: str) -> int:
        seen: list[str] = []

        def record(*args: object) -> None:
            seen.append("q")

        engine = db_session.get_bind()
        event.listen(engine, "before_cursor_execute", record)
        try:
            assert admin.get(f"{URL}{query}").status_code == 200
        finally:
            event.remove(engine, "before_cursor_execute", record)
        return len(seen)

    assert count_for("?limit=1") == count_for("?limit=100")


def test_signed_out_is_401_and_non_admins_are_403(
    app_factory: AppFactory, client: TestClient
) -> None:
    assert client.get(URL).json() == {
        "code": "not_signed_in",
        "message": "Sign in to continue.",
        "fields": {},
    }
    for who in ("nour", "layla"):
        other = client_for(app_factory())
        _sign_in(other, who)
        response = other.get(URL)
        assert response.status_code == 403
        assert response.json()["code"] == "forbidden"


def test_the_link_to_an_account_is_never_public(client: TestClient, db_session: Session) -> None:
    run_seeds(db_session.connection())
    assert "user_id" not in client.get("/api/trainers").text
    assert "user_id" not in client.get("/api/trainers/layla-haddad").text
    layla = db_session.scalars(select(Trainer).where(Trainer.slug == "layla-haddad")).one()
    assert layla.user_id is not None


def test_seeding_twice_changes_nothing(db_session: Session) -> None:
    run_seeds(db_session.connection())
    before = list(
        db_session.execute(select(Account.email, Account.created_at).order_by(Account.id))
    )
    run_seeds(db_session.connection())
    after = list(db_session.execute(select(Account.email, Account.created_at).order_by(Account.id)))
    assert before == after and len(after) == 7


def test_only_the_callers_own_row_is_self_even_with_a_namesake(
    admin: TestClient, db_session: Session
) -> None:
    muna_name = admin.get(URL).json()["items"][-1]["display_name"]
    db_session.execute(
        update(Account).where(Account.email == "nour@tadrij.example").values(display_name=muna_name)
    )
    db_session.flush()
    items = admin.get(URL).json()["items"]
    assert {i["email"].split("@")[0] for i in items if i["is_self"]} == {"muna"}
    assert [i["display_name"] for i in items].count(muna_name) == 2
