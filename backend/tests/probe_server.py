"""ASGI app for the server-level log test: `uvicorn tests.probe_server:app` with the probes."""

from app.core.app_factory import create_app
from tests.conftest import make_settings
from tests.probes import probe_router

app = create_app(make_settings(), extra_routers=[probe_router])
