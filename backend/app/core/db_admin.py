"""Drop and recreate a whole database, guarded by its name (dev reset, test and e2e runs).

`python -m app.core.db_admin {ensure|recreate} [--require-prefix P] [--refuse-prefix P ...]`
acts on the database in `DATABASE_URL`; the URL never appears on the command line.
"""

import argparse
import re

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.core.settings import get_settings

_SAFE_NAME = re.compile(r"^[a-z][a-z0-9_]{0,62}$")


class DatabaseNameRefusedError(RuntimeError):
    """The database name fails the guard for this operation."""


def check_database_name(
    name: str, require_prefix: str | None = None, refuse_prefixes: tuple[str, ...] = ()
) -> None:
    """Raise unless `name` is a plain identifier that passes the prefix rules."""
    if not _SAFE_NAME.match(name):
        raise DatabaseNameRefusedError(f"Database name {name!r} is not a plain identifier")
    if require_prefix is not None and not name.startswith(require_prefix):
        raise DatabaseNameRefusedError(
            f"Refusing database {name!r}: name must start with {require_prefix!r}"
        )
    if name.startswith(refuse_prefixes):
        raise DatabaseNameRefusedError(f"Refusing database {name!r}: reserved for test runs")


def recreate_database(
    database_url: str, require_prefix: str | None = None, refuse_prefixes: tuple[str, ...] = ()
) -> None:
    """Drop the database in `database_url` (closing its connections) and create it empty."""
    url = make_url(database_url)
    name = url.database or ""
    check_database_name(name, require_prefix, refuse_prefixes)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            # The name passed the identifier check above, so quoting it is safe.
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
            connection.execute(text(f'CREATE DATABASE "{name}"'))
    finally:
        admin.dispose()


def ensure_database(
    database_url: str, require_prefix: str | None = None, refuse_prefixes: tuple[str, ...] = ()
) -> bool:
    """Create the database in `database_url` when it does not exist; True when created."""
    url = make_url(database_url)
    name = url.database or ""
    check_database_name(name, require_prefix, refuse_prefixes)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": name}
            ).first()
            if exists is None:
                connection.execute(text(f'CREATE DATABASE "{name}"'))
    finally:
        admin.dispose()
    return exists is None


def main() -> None:
    """Command-line entry: recreate the database in `DATABASE_URL`."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["ensure", "recreate"])
    parser.add_argument("--require-prefix")
    parser.add_argument("--refuse-prefix", action="append", default=[])
    args = parser.parse_args()
    url = get_settings().database_url
    name = make_url(url).database
    rules = (args.require_prefix, tuple(args.refuse_prefix))
    try:
        check_database_name(name or "", *rules)
    except DatabaseNameRefusedError as refused:
        raise SystemExit(str(refused)) from None
    if args.command == "recreate":
        recreate_database(url, *rules)
        print(f"recreated database {name}")
    elif ensure_database(url, *rules):
        print(f"created database {name}")


if __name__ == "__main__":
    main()
