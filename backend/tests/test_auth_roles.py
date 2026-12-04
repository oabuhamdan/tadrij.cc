"""Roles, panels, access policies, demo accounts and the first admin (spec feature 3 `roles`).

Rate-limit counters commit on their own connection, so the fixture below deletes the auth
buckets before and after each test (prior art `tests/test_auth_sign_in.py`).
"""

import io
import json
import os
import subprocess
import sys
from collections.abc import Iterator

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, delete, func, select, update
from sqlalchemy.orm import Session

from app.auth import create_admin
from app.auth.models import Account, AccountRole, AccountSession
from app.auth.policies import CurrentAccountDep, require_admin
from app.auth.seed import DEMO_ACCOUNTS, seed_demo_accounts
from app.core.models import RateLimitCounter
from app.core.seeding import run_seeds
from app.core.settings import get_settings
from tests.conftest import (
    BACKEND_DIR,
    FROZEN_NOW,
    AppFactory,
    client_for,
    make_settings,
    with_csrf,
)

SIGN_IN = "/api/auth/sign-in"
SIGN_UP = "/api/auth/sign-up"
VIEWER = "/api/viewer"
STUDENT_ROUTE = "/api/roles-probe/student"
ADMIN_ROUTE = "/api/roles-probe/admin"
AUTH_BUCKETS = ("sign-up", "sign-in", "sign-in-email")
DEMO = {
    "student": "nour@tadrij.example",
    "trainer": "layla@tadrij.example",
    "admin": "muna@tadrij.example",
}
NOT_SIGNED_IN = {"code": "not_signed_in", "message": "Sign in to continue.", "fields": {}}
FORBIDDEN = {"code": "forbidden", "message": "You do not have access to this.", "fields": {}}
NEW_ADMIN_PASSWORD = "a long admin passphrase"

probe_router = APIRouter(prefix="/roles-probe")


@probe_router.get("/student")
def student_only(account: CurrentAccountDep) -> dict[str, str]:
    """Any signed-in account."""
    return {"display_name": account.display_name}


@probe_router.get("/admin", dependencies=[Depends(require_admin)])
def admin_only() -> dict[str, str]:
    """Admins only."""
    return {"ok": "yes"}


def _delete_auth_buckets(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            delete(RateLimitCounter).where(RateLimitCounter.bucket.in_(AUTH_BUCKETS))
        )


@pytest.fixture(autouse=True)
def fresh_auth_buckets(engine: Engine) -> Iterator[None]:
    """Each test starts with no sign-up or sign-in attempts counted in the frozen minute."""
    _delete_auth_buckets(engine)
    yield
    _delete_auth_buckets(engine)


@pytest.fixture
def browser(app_factory: AppFactory) -> TestClient:
    """A browser of an app with the probe routes, holding a CSRF token and no session."""
    return with_csrf(client_for(app_factory(extra_routers=[probe_router])))


def _sign_in(browser: TestClient, email: str, password: str | None = None) -> None:
    """Sign in, by default with the demo password the seed used."""
    body = {"email": email, "password": password or get_settings().demo_account_password}
    assert browser.post(SIGN_IN, json=body).status_code == 200


@pytest.mark.parametrize(
    ("demo", "panels"),
    [("admin", ["student", "admin"]), ("student", ["student"]), ("trainer", ["student", "owner"])],
)
def test_a_demo_account_signs_in_and_sees_its_panels(
    browser: TestClient, demo: str, panels: list[str]
) -> None:
    _sign_in(browser, DEMO[demo])
    assert browser.get(VIEWER).json()["viewer"]["panels"] == panels


@pytest.mark.parametrize("route", [STUDENT_ROUTE, ADMIN_ROUTE])
def test_a_visitor_is_refused_by_both_policies(browser: TestClient, route: str) -> None:
    response = browser.get(route)
    assert (response.status_code, response.json()) == (401, NOT_SIGNED_IN)


def test_a_student_passes_require_student_and_not_require_admin(browser: TestClient) -> None:
    _sign_in(browser, DEMO["student"])
    assert browser.get(STUDENT_ROUTE).json() == {"display_name": "نور سليمان"}
    response = browser.get(ADMIN_ROUTE)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)


def test_a_trainer_is_not_an_admin(browser: TestClient) -> None:
    _sign_in(browser, DEMO["trainer"])
    assert browser.get(ADMIN_ROUTE).status_code == 403


def test_an_admin_passes_both_policies(browser: TestClient) -> None:
    _sign_in(browser, DEMO["admin"])
    assert browser.get(STUDENT_ROUTE).status_code == 200
    assert browser.get(ADMIN_ROUTE).json() == {"ok": "yes"}


def test_deleting_an_account_deletes_its_sessions_and_roles(
    browser: TestClient, db_session: Session
) -> None:
    _sign_in(browser, DEMO["admin"])
    account_id = db_session.scalars(select(Account.id).where(Account.email == DEMO["admin"])).one()
    db_session.execute(delete(Account).where(Account.id == account_id))
    sessions = select(func.count()).where(AccountSession.account_id == account_id)
    roles = select(func.count()).where(AccountRole.account_id == account_id)
    assert (db_session.scalar(sessions), db_session.scalar(roles)) == (0, 0)
    assert browser.get(STUDENT_ROUTE).status_code == 401


def _demo_rows(db_session: Session) -> tuple[int, int]:
    emails = [demo.email for demo in DEMO_ACCOUNTS]
    accounts = db_session.scalar(select(func.count()).where(Account.email.in_(emails)))
    roles = db_session.scalar(
        select(func.count()).select_from(AccountRole).join(Account).where(Account.email.in_(emails))
    )
    return accounts or 0, roles or 0


def test_seeding_again_keeps_one_row_per_demo_account_and_a_changed_hash(
    connection: Connection, db_session: Session
) -> None:
    changed = update(Account).where(Account.email == DEMO["student"]).values(password_hash="x")
    db_session.execute(changed)
    db_session.flush()
    run_seeds(connection)
    run_seeds(connection)
    assert _demo_rows(db_session) == (3, 2)
    stored = select(Account.password_hash).where(Account.email == DEMO["student"])
    assert db_session.scalar(stored) == "x"


def test_production_seeds_no_demo_accounts(db_session: Session) -> None:
    db_session.execute(delete(Account).where(Account.email.in_(DEMO.values())))
    seed_demo_accounts(db_session, make_settings(app_env="production"))
    assert _demo_rows(db_session) == (0, 0)


def _run_command(
    monkeypatch: pytest.MonkeyPatch,
    connection: Connection,
    email: str,
    stdin: str,
    *flags: str,
) -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
    argv = ["--email", email, "--name", "Sami Admin", *flags]
    return create_admin.main(argv, bind=connection)


def _sign_up_huda(browser: TestClient) -> None:
    sign_up = {"display_name": "Huda", "email": "huda@mail.com", "password": "huda password"}
    assert browser.post(SIGN_UP, json=sign_up).status_code == 201


def _panels(browser: TestClient, email: str, password: str) -> list[str]:
    _sign_in(browser, email, password)
    panels: list[str] = browser.get(VIEWER).json()["viewer"]["panels"]
    return panels


def test_create_admin_makes_an_admin_who_can_sign_in(
    monkeypatch: pytest.MonkeyPatch,
    connection: Connection,
    browser: TestClient,
    capsys: pytest.CaptureFixture[str],
) -> None:
    stdin = f"{NEW_ADMIN_PASSWORD}\n{NEW_ADMIN_PASSWORD}\n"
    assert _run_command(monkeypatch, connection, " Sami@Tadrij.example ", stdin) == 0
    _sign_in(browser, "sami@tadrij.example", NEW_ADMIN_PASSWORD)
    assert browser.get(VIEWER).json()["viewer"] == {
        "display_name": "Sami Admin",
        "panels": ["student", "admin"],
        "email_verified": True,
    }
    output = capsys.readouterr()
    assert "(new account) is an admin." in output.out
    assert NEW_ADMIN_PASSWORD not in output.out + output.err


def test_create_admin_refuses_an_existing_account_without_the_flag(
    monkeypatch: pytest.MonkeyPatch,
    connection: Connection,
    browser: TestClient,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _sign_up_huda(browser)
    stdin = "huda password\nhuda password\n"
    assert _run_command(monkeypatch, connection, "huda@mail.com", stdin) == 1
    assert capsys.readouterr().err.startswith(
        "Refused: email: an account with this email already exists; pass --existing"
    )
    assert _panels(browser, "huda@mail.com", "huda password") == ["student"]


def test_create_admin_existing_refuses_a_wrong_current_password(
    monkeypatch: pytest.MonkeyPatch,
    connection: Connection,
    browser: TestClient,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _sign_up_huda(browser)
    args = (monkeypatch, connection, "huda@mail.com", "not huda password\n", "--existing")
    assert _run_command(*args) == 1
    output = capsys.readouterr()
    assert output.err == "Refused: password: the current password is incorrect\n"
    assert "not huda password" not in output.out + output.err
    assert _panels(browser, "huda@mail.com", "huda password") == ["student"]


def test_create_admin_existing_grants_admin_with_the_current_password(
    monkeypatch: pytest.MonkeyPatch,
    connection: Connection,
    browser: TestClient,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _sign_up_huda(browser)
    args = (monkeypatch, connection, "huda@mail.com", "huda password\n", "--existing")
    assert _run_command(*args) == 0
    output = capsys.readouterr()
    assert output.out.endswith("(existing account) is an admin.\n")
    assert "huda password" not in output.out + output.err
    _sign_in(browser, "huda@mail.com", "huda password")
    assert browser.get(VIEWER).json()["viewer"] == {
        "display_name": "Huda",
        "panels": ["student", "admin"],
        "email_verified": False,
    }


def test_create_admin_existing_refuses_an_email_with_no_account(
    monkeypatch: pytest.MonkeyPatch,
    connection: Connection,
    db_session: Session,
    capsys: pytest.CaptureFixture[str],
) -> None:
    args = (monkeypatch, connection, "new@tadrij.example", "whatever pass\n", "--existing")
    assert _run_command(*args) == 1
    assert capsys.readouterr().err.startswith("Refused: email: no account has this email")
    new_accounts = select(func.count()).where(Account.email == "new@tadrij.example")
    assert db_session.scalar(new_accounts) == 0


@pytest.mark.parametrize(
    ("email", "stdin", "reason"),
    [
        ("new@tadrij.example", "seven77\nseven77\n", "password"),
        (
            "new@tadrij.example",
            f"{NEW_ADMIN_PASSWORD}\n{NEW_ADMIN_PASSWORD}x\n",
            "password: the two entries do not match",
        ),
        ("new@tadrij.example", f"{NEW_ADMIN_PASSWORD}\n", "password: the repeat is missing"),
        ("not-an-email", f"{NEW_ADMIN_PASSWORD}\n{NEW_ADMIN_PASSWORD}\n", "email"),
    ],
    ids=["seven-characters", "mismatched-repeat", "missing-repeat", "malformed-email"],
)
def test_create_admin_refuses_bad_input_naming_the_field(
    monkeypatch: pytest.MonkeyPatch,
    connection: Connection,
    db_session: Session,
    capsys: pytest.CaptureFixture[str],
    email: str,
    stdin: str,
    reason: str,
) -> None:
    assert _run_command(monkeypatch, connection, email, stdin) == 1
    output = capsys.readouterr()
    assert output.err.startswith(f"Refused: {reason}")
    assert "seven77" not in output.out + output.err
    assert NEW_ADMIN_PASSWORD not in output.out + output.err
    new_accounts = select(func.count()).where(Account.email == "new@tadrij.example")
    assert db_session.scalar(new_accounts) == 0


@pytest.mark.parametrize("argv", [["--name", "Sami"], ["--email", "sami@tadrij.example"]])
def test_create_admin_exits_1_when_an_argument_is_missing(
    capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        create_admin.main(argv)
    assert exit_info.value.code == 1
    assert "Refused: the following arguments are required" in capsys.readouterr().err


def test_create_admin_run_logs_the_grant_as_a_json_line(engine: Engine) -> None:
    """A real run (its own process, the slot's database) writes `auth.admin_granted` to
    stdout through the app's logging, with no email or password."""
    email = "cli-admin@tadrij.example"
    env = {
        "PATH": os.environ["PATH"],
        "APP_ENV": "test",
        "DATABASE_URL": engine.url.render_as_string(hide_password=False),
        "SECRET_KEY": "test-secret-key-that-is-long-enough-0123456789",
        "APP_NOW": FROZEN_NOW,
    }
    try:
        result = subprocess.run(
            [sys.executable, "-m", "app.auth.create_admin", "--email", email, "--name", "Cli"],
            cwd=BACKEND_DIR,
            env=env,
            input=f"{NEW_ADMIN_PASSWORD}\n{NEW_ADMIN_PASSWORD}\n",
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
    finally:
        with engine.begin() as cleanup:
            cleanup.execute(delete(Account).where(Account.email == email))
    assert result.returncode == 0, result.stderr
    log_lines = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    grants = [line for line in log_lines if line["msg"].startswith("auth.admin_granted")]
    assert len(grants) == 1
    assert grants[0]["msg"].endswith("account=new")
    assert "cli-admin" not in result.stdout + result.stderr
    assert NEW_ADMIN_PASSWORD not in result.stdout + result.stderr
