"""Routers and seeds are found by package scan; seeds run in DEPENDS_ON order."""

import importlib
import sys
import textwrap
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, func, inspect, select

from app.core.db import Base
from app.core.discovery import SeedOrderError, discover_routers, discover_seeds
from app.core.seeding import run_seeds

MakePackage = Callable[[dict[str, str]], str]

ROUTER = """
from fastapi import APIRouter, Depends
from app.core.access import public
router = APIRouter(prefix="/{name}", dependencies=[Depends(public)])
"""


def seed_module(depends_on: tuple[str, ...]) -> str:
    return textwrap.dedent(f"""
        DEPENDS_ON = {depends_on!r}
        def seed(session):
            pass
    """)


@pytest.fixture
def make_package(tmp_path: Path) -> Iterator[MakePackage]:
    """Write a throw-away top-level package `{relative path: source}` and return its name."""
    created: list[str] = []

    def make(files: dict[str, str]) -> str:
        name = f"fakeapp_{uuid.uuid4().hex[:8]}"
        for relative, source in {"__init__.py": "", **files}.items():
            path = tmp_path / name / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            (path.parent / "__init__.py").touch()
            path.write_text(source)
        created.append(name)
        importlib.invalidate_caches()
        return name

    sys.path.insert(0, str(tmp_path))
    yield make
    sys.path.remove(str(tmp_path))
    for name in created:
        for module in [m for m in sys.modules if m == name or m.startswith(f"{name}.")]:
            del sys.modules[module]


def test_routers_of_every_feature_are_found_without_a_list(make_package: MakePackage) -> None:
    package = make_package(
        {
            "zeta/router.py": ROUTER.format(name="zeta"),
            "alpha/router.py": ROUTER.format(name="alpha"),
            "core/router.py": ROUTER.format(name="core"),
            "nofeature/models.py": "",
        }
    )
    assert [router.prefix for router in discover_routers(package)] == ["/alpha", "/zeta"]


def test_the_system_feature_is_mounted_by_discovery(client: TestClient) -> None:
    assert client.get("/api/health").status_code == 200


def test_seeds_run_in_dependency_order_with_ties_by_name(make_package: MakePackage) -> None:
    package = make_package(
        {
            "paths/seed.py": seed_module(("accounts",)),
            "live/seed.py": seed_module(("paths", "accounts")),
            "accounts/seed.py": seed_module(()),
            "badges/seed.py": seed_module(()),
        }
    )
    order = [step.feature for step in discover_seeds(package)]
    assert order == ["accounts", "badges", "paths", "live"]


def test_an_unknown_seed_dependency_is_an_error(make_package: MakePackage) -> None:
    package = make_package({"paths/seed.py": seed_module(("accounts",))})
    with pytest.raises(SeedOrderError, match="unknown seeds: \\['accounts'\\]"):
        discover_seeds(package)


def test_a_seed_cycle_is_an_error(make_package: MakePackage) -> None:
    package = make_package(
        {
            "a/seed.py": seed_module(("b",)),
            "b/seed.py": seed_module(("a",)),
            "c/seed.py": seed_module(()),
        }
    )
    with pytest.raises(SeedOrderError, match="cycle: \\['a', 'b'\\]"):
        discover_seeds(package)


def test_running_the_seeds_again_changes_nothing(connection: Connection) -> None:
    """Every table keeps its row count when the app's seeds run a second time."""
    tables = [
        table for table in Base.metadata.sorted_tables if inspect(connection).has_table(table.name)
    ]

    def counts() -> dict[str, int]:
        return {
            table.name: connection.scalar(select(func.count()).select_from(table)) or 0
            for table in tables
        }

    before = counts()
    run_seeds(connection)
    assert counts() == before
