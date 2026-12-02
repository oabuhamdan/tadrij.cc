"""Fixtures of the `seo` tests (a pytest plugin: test modules list it in `pytest_plugins`)."""

from collections.abc import Callable, Iterator
from datetime import timedelta
from pathlib import Path as FilePath

import pytest
from fastapi.testclient import TestClient

from app.core import clock
from tests.conftest import AppFactory, client_for, make_settings
from tests.seo_support import SHELL


@pytest.fixture
def shell_file(tmp_path: FilePath) -> FilePath:
    """A shell with both markers, as a file (the tests' `WEB_SHELL_URL`)."""
    path = tmp_path / "index.html"
    path.write_text(SHELL, encoding="utf-8")
    return path


@pytest.fixture
def seo_client(app_factory: AppFactory, shell_file: FilePath) -> TestClient:
    """A client of an app whose shell is the fixture file and whose origin is a test domain."""
    settings = {"web_shell_url": str(shell_file), "public_base_url": "https://masar.test"}
    return client_for(app_factory(**settings))


@pytest.fixture
def advance_clock() -> Iterator[Callable[[timedelta], None]]:
    """Move the app clock forward (restored afterwards): how tests wait out a cache."""

    def advance(by: timedelta) -> None:
        moved = (clock.now() + by).isoformat()
        clock.configure(make_settings(masar_now=moved))

    yield advance
    clock.configure(make_settings())
