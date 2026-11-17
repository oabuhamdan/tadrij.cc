"""System rules: whether the database answers, and what the app clock says."""

from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from app.core import clock
from app.system.schemas import TimeOut


def database_answers(probe_engine: Engine) -> bool:
    """True when `SELECT 1` succeeds within the probe engine's connect and statement timeouts."""
    try:
        with probe_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except DBAPIError:
        return False
    return True


def current_time() -> TimeOut:
    """The app clock's reading (`MASAR_NOW` / `MASAR_TZ`)."""
    return TimeOut(now=clock.now(), timezone=clock.zone().key, frozen=clock.is_frozen())
