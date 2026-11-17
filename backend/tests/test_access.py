"""Deny by default: the app refuses to start when an /api route declares no access policy."""

import pytest

from app.core.access import MissingAccessPolicyError
from tests.conftest import AppFactory
from tests.probes import unguarded_router


def test_a_route_without_a_policy_refuses_to_start(app_factory: AppFactory) -> None:
    with pytest.raises(MissingAccessPolicyError, match=r"GET /api/unguarded/open"):
        app_factory(extra_routers=[unguarded_router])


def test_every_discovered_route_declares_a_policy(app_factory: AppFactory) -> None:
    paths = app_factory().openapi()["paths"]
    assert {"/api/health", "/api/time"} <= paths.keys()
