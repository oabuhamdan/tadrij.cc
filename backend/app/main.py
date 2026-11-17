"""ASGI entry point: `uvicorn app.main:app` builds the API from the environment."""

from app.core.app_factory import create_app
from app.core.settings import get_settings

app = create_app(get_settings())
