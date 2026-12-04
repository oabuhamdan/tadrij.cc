"""Production refuses unsafe settings (the error names the key, never the value)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.app_factory import create_app
from app.core.settings import DEV_SECRET_KEY, UnsafeConfigurationError
from tests.conftest import make_settings

STRONG_SECRET = "prod-secret-0123456789abcdefghijklmnopqrstuvwxyz"
PRODUCTION: dict[str, Any] = {
    "app_env": "production",
    "secret_key": STRONG_SECRET,
    "app_now": None,
    "cors_origins": "https://tadrij.example.org",
    "database_url": "postgresql+psycopg://tadrij:prod-db-password-123@db:5432/tadrij",
    "contact_email": "hello@tadrij.org",
    "mail_backend": "smtp",
    "smtp_host": "smtp.tadrij.org",
    "mail_from": "no-reply@tadrij.org",
    "public_base_url": "https://tadrij.org",
    "demo_invitation_token": "",
    "og_font_path": __file__,  # any existing file: production only checks that the font is there
}


def production(**overrides: Any) -> dict[str, Any]:
    return {**PRODUCTION, **overrides}


@pytest.mark.parametrize(
    ("key", "overrides", "secret"),
    [
        ("SECRET_KEY", {"secret_key": DEV_SECRET_KEY}, DEV_SECRET_KEY),
        ("SECRET_KEY", {"secret_key": "s" * 31}, "s" * 31),
        ("APP_NOW", {"app_now": "2026-10-20T17:00:00+03:00"}, "2026-10-20"),
        ("CORS_ORIGINS", {"cors_origins": "*"}, "'*'"),
        (
            "CORS_ORIGINS",
            {"cors_origins": "https://tadrij.example.org,http://localhost:5273"},
            "localhost",
        ),
        ("CORS_ORIGINS", {"cors_origins": "https://127.0.0.1"}, "https://127.0.0.1"),
        ("CORS_ORIGINS", {"cors_origins": "http://tadrij.example.org"}, "tadrij.example.org"),
        ("CORS_ORIGINS", {"cors_origins": "https://"}, "'https://'"),
        ("CORS_ORIGINS", {"cors_origins": "https://tadrij.example.org/app"}, "/app"),
        ("CORS_ORIGINS", {"cors_origins": "https://admin@tadrij.example.org"}, "admin@"),
        ("CORS_ORIGINS", {"cors_origins": "https://tadrij.example.org:99999"}, "99999"),
        ("PUBLIC_BASE_URL", {"public_base_url": "http://tadrij.org"}, "http://tadrij.org"),
        ("PUBLIC_BASE_URL", {"public_base_url": "https://localhost"}, "localhost"),
        ("PUBLIC_BASE_URL", {"public_base_url": "https://app.tadrij.example"}, "app.tadrij"),
        (
            "DEMO_INVITATION_TOKEN",
            {"demo_invitation_token": "t" * 40},
            "t" * 40,
        ),
        (
            "DATABASE_URL",
            {"database_url": "postgresql+psycopg://tadrij:tadrij-dev@db:5432/tadrij"},
            "tadrij-dev",
        ),
        ("OG_FONT_PATH", {"og_font_path": "/no/such/font.ttf"}, "/no/such"),
    ],
)
def test_production_refuses_an_unsafe_setting(
    key: str, overrides: dict[str, Any], secret: str
) -> None:
    with pytest.raises(UnsafeConfigurationError) as refused:
        create_app(make_settings(**production(**overrides)))
    assert key in str(refused.value)
    assert secret not in str(refused.value)


def test_a_non_https_media_base_is_refused_in_every_environment() -> None:
    with pytest.raises(ValidationError) as refused:
        create_app(make_settings(**production(media_base_url="http://cdn.example.org")))
    assert "media_base_url" in str(refused.value)
    with pytest.raises(ValidationError):
        make_settings(media_base_url="http://cdn.example.org")


def test_a_valid_production_config_starts_without_docs() -> None:
    client = TestClient(create_app(make_settings(**production())))
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/api/time").json()["frozen"] is False


def test_docs_are_served_outside_production(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    assert "/api/health" in client.get("/openapi.json").json()["paths"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("max_request_bytes", 1023),
        ("max_request_bytes", 10 * 1024 * 1024 + 1),
        ("rate_limit_writes_per_minute", 0),
        ("rate_limit_writes_per_minute", 1001),
        ("media_allowed_hosts", "https://www.youtube-nocookie.com"),
        ("log_level", "LOUD"),
    ],
)
def test_settings_outside_their_limits_are_refused(key: str, value: object) -> None:
    with pytest.raises(ValidationError):
        make_settings(**{key: value})


def test_settings_at_their_limits_are_accepted() -> None:
    low = make_settings(max_request_bytes=1024, rate_limit_writes_per_minute=1)
    high = make_settings(max_request_bytes=10 * 1024 * 1024, rate_limit_writes_per_minute=1000)
    assert (low.max_request_bytes, high.rate_limit_writes_per_minute) == (1024, 1000)
