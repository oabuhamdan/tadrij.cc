"""PUT /api/admin/users/{id}/roles (spec feature 2 `role-management`): grants, guards, access."""

import logging
import threading
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, func, select
from sqlalchemy.orm import Session

from app.admin_users import roles_service
from app.admin_users.schemas import RolesForm
from app.auth.models import Account, AccountRole
from app.auth.schemas import Role
from app.core import clock
from app.core.errors import ApiError
from app.core.models import RateLimitCounter
from app.core.settings import get_settings
from app.trainers.models import Trainer
from tests.conftest import AppFactory, client_for, with_csrf

BUCKETS = ("sign-in", "sign-in-email", "admin-write")
USERS = "/api/admin/users"


def _clear_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(BUCKETS)))


@pytest.fixture(autouse=True)
def _clean_buckets(engine: Engine) -> Iterator[None]:
    """Throttle counters commit on their own connection; clear them around each test."""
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
    return with_csrf(client)


@pytest.fixture
def admin(client: TestClient) -> TestClient:
    return _sign_in(client, "muna")


def _id(db: Session, who: str) -> int:
    return db.scalars(select(Account.id).where(Account.email == f"{who}@tadrij.example")).one()


def _put(client: TestClient, account_id: object, body: object) -> "tuple[int, dict[str, object]]":
    response = client.put(f"{USERS}/{account_id}/roles", json=body)
    return response.status_code, response.json()


def _roles_rows(db: Session, account_id: int) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(AccountRole)
            .where(AccountRole.account_id == account_id)
        )
        or 0
    )


def test_granting_trainer_is_idempotent_and_reversible(
    admin: TestClient, db_session: Session
) -> None:
    nour = _id(db_session, "nour")
    body = {"trainer": True, "admin": False}
    status, user = _put(admin, nour, body)
    assert status == 200 and user["roles"] == ["trainer"] and user["id"] == nour
    assert _put(admin, nour, body) == (200, user)
    assert _roles_rows(db_session, nour) == 1
    counts = admin.get(f"{USERS}?role=trainer").json()
    assert counts["counts"]["trainer"] == 5 and counts["counts"]["student"] == 1
    assert nour in [item["id"] for item in counts["items"]]
    status, user = _put(admin, nour, {"trainer": False, "admin": False})
    assert status == 200 and user["roles"] == ["student"]


def test_admin_grant_and_revoke_apply_on_the_next_request(
    app_factory: AppFactory, admin: TestClient, db_session: Session
) -> None:
    nour = _id(db_session, "nour")
    other = _sign_in(client_for(app_factory()), "nour")
    assert other.get(USERS).status_code == 403
    assert _put(admin, nour, {"trainer": False, "admin": True})[1]["roles"] == ["admin"]
    assert other.get(USERS).status_code == 200
    assert _put(admin, nour, {"trainer": False, "admin": False})[0] == 200
    assert other.get(USERS).status_code == 403


def test_an_admin_cannot_remove_their_own_admin_role(
    admin: TestClient, db_session: Session
) -> None:
    status, body = _put(admin, _id(db_session, "muna"), {"trainer": False, "admin": False})
    assert (status, body["code"]) == (409, "cannot_remove_own_admin")
    assert admin.get(USERS).status_code == 200


def test_with_two_admins_one_can_remove_the_other_but_not_themselves(
    admin: TestClient, db_session: Session
) -> None:
    nour, muna = _id(db_session, "nour"), _id(db_session, "muna")
    _put(admin, nour, {"trainer": False, "admin": True})
    nour_client = _sign_in(client_for(admin.app), "nour")  # type: ignore[arg-type]
    assert _put(admin, nour, {"trainer": False, "admin": False})[0] == 200
    _put(admin, nour, {"trainer": False, "admin": True})
    status, _ = _put(nour_client, muna, {"trainer": False, "admin": False})
    assert status == 200
    status, body = _put(nour_client, nour, {"trainer": False, "admin": False})
    assert (status, body["code"]) == (409, "cannot_remove_own_admin")


def test_removing_the_only_admin_gives_last_admin(db_session: Session) -> None:
    """Boundary: exactly one admin; a service call by anyone else cannot remove them."""
    muna = _id(db_session, "muna")
    with pytest.raises(ApiError) as caught:
        roles_service.set_roles(db_session, 0, muna, RolesForm(trainer=False, admin=False))
    assert (caught.value.status, caught.value.code) == (409, "last_admin")


def test_a_demoted_actor_cannot_remove_another_admin(db_session: Session) -> None:
    muna, nour = _id(db_session, "muna"), _id(db_session, "nour")
    roles_service.set_roles(db_session, muna, nour, RolesForm(trainer=False, admin=True))
    with pytest.raises(ApiError) as caught:
        roles_service.set_roles(db_session, 0, nour, RolesForm(trainer=False, admin=False))
    assert (caught.value.status, caught.value.code) == (403, "forbidden")


def test_trainer_cannot_be_removed_from_a_path_owner(
    admin: TestClient, db_session: Session
) -> None:
    layla, omar = _id(db_session, "layla"), _id(db_session, "omar")
    status, body = _put(admin, layla, {"trainer": False, "admin": False})
    assert (status, body["code"]) == (409, "owns_paths")
    assert admin.get(f"{USERS}?role=owner").json()["total"] == 2
    status, user = _put(admin, omar, {"trainer": False, "admin": False})
    assert status == 200 and user["roles"] == ["student"]
    profile = db_session.scalars(select(Trainer.user_id).where(Trainer.slug == "omar-khatib")).one()
    assert profile == omar


@pytest.mark.parametrize(
    ("account_id", "body", "expected"),
    [
        (99999, {"trainer": True, "admin": False}, 404),
        (0, {"trainer": True, "admin": False}, 422),
        ("abc", {"trainer": True, "admin": False}, 422),
        (9223372036854775808, {"trainer": True, "admin": False}, 422),
        (1, {"trainer": True}, 422),
        (1, {"trainer": "yes", "admin": False}, 422),
        (1, {"trainer": 1, "admin": False}, 422),
        (1, {"trainer": True, "admin": False, "owner": True}, 422),
        (1, {"trainer": True, "admin": False, "student": True}, 422),
    ],
)
def test_bad_ids_and_bodies(
    admin: TestClient, account_id: object, body: object, expected: int
) -> None:
    status, payload = _put(admin, account_id, body)
    assert status == expected
    if expected == 404:
        assert payload["code"] == "user_not_found"
    else:
        assert payload["code"] == "validation_error"


def test_a_change_is_logged_with_ids_only(
    admin: TestClient, db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    nour = _id(db_session, "nour")
    with caplog.at_level(logging.INFO, logger="tadrij.admin"):
        _put(admin, nour, {"trainer": True, "admin": False})
    lines = [r.getMessage() for r in caplog.records if r.name == "tadrij.admin"]
    assert lines == [
        f"admin.roles_changed actor={_id(db_session, 'muna')} target={nour} "
        "granted=trainer revoked="
    ]
    assert "nour" not in lines[0] and "@" not in lines[0]


def test_access_is_admin_only_and_csrf_protected(
    app_factory: AppFactory, client: TestClient, db_session: Session
) -> None:
    nour = _id(db_session, "nour")
    url, body = f"{USERS}/{nour}/roles", {"trainer": True, "admin": False}
    assert with_csrf(client_for(app_factory())).put(url, json=body).status_code == 401
    assert (
        with_csrf(client_for(app_factory())).put(url, json=body).json()["code"] == "not_signed_in"
    )
    for who in ("nour", "layla"):
        other = _sign_in(client_for(app_factory()), who)
        response = other.put(url, json=body)
        assert (response.status_code, response.json()["code"]) == (403, "forbidden")
    signed_in = _sign_in(client_for(app_factory()), "muna")
    del signed_in.headers["X-CSRF-Token"]
    response = signed_in.put(url, json=body)
    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")


def test_role_changes_are_rate_limited(app_factory: AppFactory, db_session: Session) -> None:
    """The `admin-write` bucket refuses the request after the configured number per minute."""
    limited = _sign_in(client_for(app_factory(rate_limit_writes_per_minute=2)), "muna")
    url, body = f"{USERS}/{_id(db_session, 'nour')}/roles", {"trainer": True, "admin": False}
    assert [limited.put(url, json=body).status_code for _ in range(2)] == [200, 200]
    refused = limited.put(url, json=body)
    assert (refused.status_code, refused.json()["code"]) == (429, "rate_limited")


def test_the_response_has_no_secrets_and_the_query_count_is_fixed(
    admin: TestClient, db_session: Session
) -> None:
    def queries(who: str, body: dict[str, bool]) -> int:
        seen: list[str] = []

        def record(*args: object) -> None:
            seen.append("q")

        engine = db_session.get_bind()
        event.listen(engine, "before_cursor_execute", record)
        try:
            status, user = _put(admin, _id(db_session, who), body)
            assert status == 200
            assert set(user) == {
                "id",
                "display_name",
                "email",
                "roles",
                "paths",
                "created_at",
                "is_self",
            }
        finally:
            event.remove(engine, "before_cursor_execute", record)
        return len(seen)

    first = queries("nour", {"trainer": True, "admin": False})
    second = queries("ahmad", {"trainer": True, "admin": False})
    assert first == second


def test_two_admins_removing_each_other_leave_one(engine: Engine) -> None:
    """Real concurrent sessions: the second revocation waits for the first and is refused."""
    admins = _make_committed_admins(engine)
    first_id, second_id = admins
    first, second = Session(engine), Session(engine)
    try:
        outcome: list[str] = []

        def second_removes_first() -> None:
            try:
                roles_service.set_roles(
                    second, second_id, first_id, RolesForm(trainer=False, admin=False)
                )
                second.commit()
                outcome.append("ok")
            except ApiError as error:
                second.rollback()
                outcome.append(error.code)

        roles_service.set_roles(first, first_id, second_id, RolesForm(trainer=False, admin=False))
        thread = threading.Thread(target=second_removes_first)
        thread.start()
        thread.join(timeout=0.7)
        assert thread.is_alive(), "the second revocation must wait for the first one's locks"
        first.commit()
        thread.join(timeout=5)
        assert outcome == ["last_admin"]
        with Session(engine) as check:
            holders = set(
                check.scalars(select(AccountRole.account_id).where(AccountRole.role == "admin"))
            )
        assert holders == {first_id}
    finally:
        first.rollback()
        second.rollback()
        first.close()
        second.close()
        _remove_committed_admins(engine, admins)


MUNA_EMAIL = "muna@tadrij.example"


def _make_committed_admins(engine: Engine) -> tuple[int, int]:
    """Make exactly two committed admins (the seeded one steps aside); undone by the caller."""
    with Session(engine) as db, db.begin():
        db.execute(
            delete(AccountRole).where(
                AccountRole.role == "admin",
                AccountRole.account_id
                == select(Account.id).where(Account.email == MUNA_EMAIL).scalar_subquery(),
            )
        )
        ids: list[int] = []
        for name in ("race-one", "race-two"):
            account = Account(
                email=f"{name}@tadrij.example",
                display_name=name,
                password_hash="x",
                created_at=clock.now(),
            )
            db.add(account)
            db.flush()
            db.add(AccountRole(account_id=account.id, role="admin", granted_at=clock.now()))
            ids.append(account.id)
    return ids[0], ids[1]


def _remove_committed_admins(engine: Engine, ids: tuple[int, int]) -> None:
    """Delete the two race accounts and give the seeded admin her role back."""
    with Session(engine) as db, db.begin():
        db.execute(delete(Account).where(Account.id.in_(ids)))
        muna = db.scalars(select(Account.id).where(Account.email == MUNA_EMAIL)).one()
        db.add(AccountRole(account_id=muna, role=Role.admin.value, granted_at=clock.now()))
