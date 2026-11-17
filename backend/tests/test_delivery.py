"""The production deploy fails loudly until real secrets are set (spec feature 4 `delivery`).

`deploy/docker-compose.yml` runs `alembic upgrade head` (service `migrate`) before the API, with
the environment built from `deploy/.env`. These tests run that command the same way, with the
committed placeholders of `deploy/.env.example`, against a database name that does not exist:
a refusal must come from the production checks before any connection is tried.
"""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url

from tests.conftest import BACKEND_DIR, throwaway_database_url

DEPLOY_ENV_EXAMPLE = BACKEND_DIR.parent / "deploy" / ".env.example"
ALEMBIC = Path(sys.executable).parent / "alembic"
REAL_SECRET = "a3f1c9e07b5d4e2a8c6f0b1d9e7a5c3f1b2d4e6a8c0f2e4d6b8a0c2e4f6a8b0c"


def deploy_placeholders() -> dict[str, str]:
    """The key=value lines of `deploy/.env.example`."""
    lines = DEPLOY_ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    pairs = (line.split("=", 1) for line in lines if line and not line.startswith("#"))
    return {key: value for key, value in pairs}


def migrate_with(**overrides: str) -> subprocess.CompletedProcess[str]:
    """`alembic upgrade head` with the environment compose gives the `migrate` service."""
    values = {**deploy_placeholders(), **overrides}
    url = make_url(throwaway_database_url()).set(
        username=values["POSTGRES_USER"],
        password=values["POSTGRES_PASSWORD"],
        database="masar_test_9_never_created",
    )
    env = {
        "PATH": os.environ["PATH"],
        "MASAR_ENV": "production",
        "MASAR_NOW": "",
        "DATABASE_URL": url.render_as_string(hide_password=False),
        "SECRET_KEY": values["SECRET_KEY"],
        "CORS_ORIGINS": values["CORS_ORIGINS"],
        "MEDIA_BASE_URL": values["MEDIA_BASE_URL"],
        "MEDIA_ALLOWED_HOSTS": values["MEDIA_ALLOWED_HOSTS"],
    }
    return subprocess.run(
        [str(ALEMBIC), "upgrade", "head"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def test_migrate_refuses_the_placeholder_secret_key() -> None:
    result = migrate_with()
    assert result.returncode != 0
    assert "Refusing to start in production: SECRET_KEY" in result.stderr
    assert deploy_placeholders()["SECRET_KEY"] not in result.stderr


def test_migrate_refuses_the_placeholder_database_password() -> None:
    result = migrate_with(SECRET_KEY=REAL_SECRET)
    assert result.returncode != 0
    assert "Refusing to start in production: DATABASE_URL" in result.stderr
    assert deploy_placeholders()["POSTGRES_PASSWORD"] not in result.stderr
