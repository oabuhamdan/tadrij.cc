"""The database guard tool refuses names its caller reserved (`make db-reset`, `make setup`).

Run as `make` runs it: `python -m app.core.db_admin ...` with the database in `DATABASE_URL`.
The names used here do not exist, so a guard that failed would show as a missing refusal.
"""

import os
import subprocess
import sys

import pytest
from sqlalchemy.engine import make_url

from tests.conftest import BACKEND_DIR, throwaway_database_url

DEV_RESET_RULES = ["--refuse-prefix", "tadrij_test_", "--refuse-prefix", "tadrij_e2e_"]


def run_db_admin(database: str, *args: str) -> subprocess.CompletedProcess[str]:
    url = make_url(throwaway_database_url()).set(database=database)
    env = {**os.environ, "DATABASE_URL": url.render_as_string(hide_password=False)}
    return subprocess.run(
        [sys.executable, "-m", "app.core.db_admin", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


@pytest.mark.parametrize("command", ["recreate", "ensure"])
@pytest.mark.parametrize("database", ["tadrij_test_9_guard", "tadrij_e2e_9_guard"])
def test_dev_commands_refuse_test_and_e2e_databases(command: str, database: str) -> None:
    result = run_db_admin(database, command, *DEV_RESET_RULES)
    assert result.returncode != 0
    assert f"Refusing database {database!r}: reserved for test runs" in result.stderr


def test_a_required_prefix_refuses_other_names() -> None:
    result = run_db_admin("tadrij", "recreate", "--require-prefix", "tadrij_e2e_")
    assert result.returncode != 0
    assert "Refusing database 'tadrij': name must start with 'tadrij_e2e_'" in result.stderr


def test_a_name_that_is_not_a_plain_identifier_is_refused() -> None:
    result = run_db_admin('tadrij"; DROP', "recreate")
    assert result.returncode != 0
    assert "is not a plain identifier" in result.stderr
