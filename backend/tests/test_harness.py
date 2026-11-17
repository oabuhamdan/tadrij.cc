"""Guards of the test harness and the app clock rule."""

import os
import subprocess
import sys

import pytest
from sqlalchemy.engine import make_url

from tests.conftest import BACKEND_DIR, throwaway_database_url

RUFF = str(BACKEND_DIR / ".venv" / "bin" / "ruff")


def test_pytest_refuses_a_database_not_named_masar_test() -> None:
    dev_url = make_url(throwaway_database_url()).set(database="masar")
    env = {**os.environ, "MASAR_TEST_DATABASE_URL": dev_url.render_as_string(hide_password=False)}
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "tests/test_access.py"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode != 0
    assert "Refusing database 'masar'" in result.stdout + result.stderr


@pytest.mark.parametrize(
    "source",
    [
        "from datetime import datetime\nx = datetime.now()\n",
        "import datetime\nx = datetime.datetime.utcnow()\n",
        "from datetime import date\nx = date.today()\n",
        "import time\nx = time.time()\n",
    ],
)
def test_reading_the_system_clock_outside_the_clock_module_fails_lint(source: str) -> None:
    result = subprocess.run(
        [RUFF, "check", "--select", "TID251", "--stdin-filename", "app/paths/service.py", "-"],
        cwd=BACKEND_DIR,
        input=source,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode != 0
    assert "app.core.clock" in result.stdout


def test_the_clock_module_may_read_the_system_clock() -> None:
    source = "from datetime import datetime\nx = datetime.now()\n"
    result = subprocess.run(
        [RUFF, "check", "--select", "TID251", "--stdin-filename", "app/core/clock.py", "-"],
        cwd=BACKEND_DIR,
        input=source,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout
