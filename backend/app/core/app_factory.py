"""Build the FastAPI app from settings: the one place features are wired together."""

from collections.abc import Sequence

from fastapi import APIRouter, Depends, FastAPI

from app.auth.account_limit import limit_account_writes
from app.core import clock, csrf, media
from app.core.access import ensure_every_route_has_policy
from app.core.db import make_engine, make_session_factory
from app.core.discovery import discover_models, discover_routers
from app.core.errors import ApiErrorBody, install_error_handlers
from app.core.logs import configure_logging
from app.core.middleware import install_middleware
from app.core.settings import Settings, ensure_safe_for_production

API_PREFIX = "/api"
HEALTH_TIMEOUT_SECONDS = 2


def create_app(settings: Settings, extra_routers: Sequence[APIRouter] = ()) -> FastAPI:
    """The API: request pipeline, error envelope, and every feature router under `/api`.

    Refuses to build (raises) when a production setting is unsafe or an `/api` route has no
    access policy. `extra_routers` is for tests only (probe routes).
    """
    ensure_safe_for_production(settings)
    clock.configure(settings)
    media.configure(settings)
    configure_logging(settings)
    docs = not settings.is_production
    app = FastAPI(
        title="Tadrij API",
        version="0.1.0",
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
        dependencies=[Depends(limit_account_writes)],
    )
    _attach_database(app, settings)
    install_error_handlers(app)
    install_middleware(app, settings, API_PREFIX)
    discover_models()
    for router in [csrf.router, *discover_routers(), *extra_routers]:
        ensure_every_route_has_policy(router, API_PREFIX)
        app.include_router(
            router,
            prefix=API_PREFIX,
            responses={"default": {"model": ApiErrorBody, "description": "Error envelope"}},
        )
    return app


def _attach_database(app: FastAPI, settings: Settings) -> None:
    """Engines live on `app.state`; nothing connects until the first request."""
    engine = make_engine(settings.database_url)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.probe_engine = make_engine(
        settings.database_url,
        connect_timeout_s=HEALTH_TIMEOUT_SECONDS,
        statement_timeout_ms=HEALTH_TIMEOUT_SECONDS * 1000,
    )
