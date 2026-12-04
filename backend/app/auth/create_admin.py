"""`python -m app.auth.create_admin --email <e> --name <n> [--existing]`: the first admin
(spec feature 3).

Passwords are read without echo from a terminal or as stdin lines otherwise, so they are never
in a file, an argument or the shell history. A new account's password is typed twice. An email
that already has an account is refused unless `--existing` is passed, and then that account's
current password must be typed: sign-up is public, so whoever signed up first with the
operator's email must not become admin (orchestrator decision, spec Deviations). Exit 0 on
success, 1 naming the field on invalid input; the password is never printed or logged.
"""

import argparse
import getpass
import logging
import sys
from collections.abc import Sequence
from typing import NoReturn

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import Connection, Engine
from sqlalchemy.orm import Session

from app.auth import passwords, service
from app.auth.models import Account
from app.auth.schemas import DisplayName, Email, Role, SignUpForm
from app.core.db import make_engine
from app.core.discovery import discover_models
from app.core.logs import configure_logging
from app.core.settings import get_settings

logger = logging.getLogger("tadrij.auth")

USAGE_ERROR_STATUS = 1


class InvalidInputError(Exception):
    """Input the command refuses; the message names the field, never its value."""


class _Parser(argparse.ArgumentParser):
    """argparse that exits 1 (the spec's status for invalid input) instead of 2."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(USAGE_ERROR_STATUS, f"Refused: {message}\n")


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = _Parser(prog="python -m app.auth.create_admin")
    parser.add_argument("--email", required=True, help="the admin's sign-in email")
    parser.add_argument("--name", required=True, help="the name to show (new accounts only)")
    parser.add_argument(
        "--existing",
        action="store_true",
        help="grant admin to the account that already has this email (asks its password)",
    )
    return parser.parse_args(argv)


def _reason(error: ValidationError) -> str:
    """The first problem's message and field, without the refused value."""
    first = error.errors(include_input=False)[0]
    field = ".".join(str(part) for part in first["loc"]) or "value"
    return f"{field}: {first['msg']}"


def _read_password_line(prompt: str, missing: str) -> str:
    """One password entry: no echo on a terminal, one stdin line (newline dropped) otherwise.

    Refuses with `missing` when stdin has ended (an empty line is an entry, not an end).
    """
    if sys.stdin.isatty():
        return getpass.getpass(prompt)
    line = sys.stdin.readline()
    if line == "":
        raise InvalidInputError(missing)
    return line.removesuffix("\n").removesuffix("\r")


def _read_new_password() -> str:
    """The new account's password, typed twice; refuses a missing or mismatched repeat."""
    first = _read_password_line("Password: ", "password: no password was entered")
    repeat = _read_password_line("Repeat password: ", "password: the repeat is missing")
    if repeat != first:
        raise InvalidInputError("password: the two entries do not match")
    return first


def _validated_email(email: str) -> str:
    try:
        return TypeAdapter(Email).validate_python(email)
    except ValidationError as error:
        raise InvalidInputError(f"email: {error.errors(include_input=False)[0]['msg']}") from None


def _new_admin_form(email: str, name: str) -> SignUpForm:
    """The sign-up rules for a new admin's name, email and password."""
    try:
        TypeAdapter(DisplayName).validate_python(name)
    except ValidationError as error:
        raise InvalidInputError(f"name: {error.errors(include_input=False)[0]['msg']}") from None
    try:
        return SignUpForm(display_name=name, email=email, password=_read_new_password())
    except ValidationError as error:
        raise InvalidInputError(_reason(error)) from None


def _confirm_existing(account: Account) -> None:
    """Proof that the operator controls `account`: its current password, typed once."""
    entry = _read_password_line(
        "Current password of the existing account: ", "password: no password was entered"
    )
    if not passwords.verify_password(account.password_hash, entry):
        raise InvalidInputError("password: the current password is incorrect")


def _create_new_admin(session: Session, email: str, name: str) -> int:
    """A new account with `admin`; its id."""
    account = service.create_account(session, _new_admin_form(email, name))
    if account is None:
        raise InvalidInputError("email: an account with this email was created meanwhile")
    service.grant_role(session, account.id, Role.admin)
    return account.id


def make_admin(session: Session, email: str, name: str, existing: bool) -> tuple[int, bool]:
    """Grant `admin` to a new account, or with `existing` to the email's account once its
    password is confirmed; returns the account id and whether it already existed."""
    normalised = _validated_email(email)
    account = service.account_with_email(session, normalised)
    if account is None and existing:
        raise InvalidInputError("email: no account has this email; leave out --existing")
    if account is None:
        return _create_new_admin(session, normalised, name), False
    if not existing:
        raise InvalidInputError(
            "email: an account with this email already exists; pass --existing and type "
            "its current password to make it an admin"
        )
    _confirm_existing(account)
    service.grant_role(session, account.id, Role.admin)
    return account.id, True


def run(email: str, name: str, existing: bool, bind: Engine | Connection) -> tuple[int, bool]:
    """`make_admin` in one transaction (a savepoint when `bind` is already in one)."""
    with Session(bind, join_transaction_mode="create_savepoint") as session, session.begin():
        return make_admin(session, email, name, existing)


def _report(args: argparse.Namespace, bind: Engine | Connection) -> int:
    """Run on `bind` and say what happened; the exit status."""
    try:
        account_id, was_existing = run(args.email, args.name, args.existing, bind)
    except InvalidInputError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return USAGE_ERROR_STATUS
    kind = "existing" if was_existing else "new"
    logger.info("auth.admin_granted account_id=%s account=%s", account_id, kind)
    print(f"Account {account_id} ({kind} account) is an admin.")
    return 0


def main(argv: Sequence[str] | None = None, bind: Engine | Connection | None = None) -> int:
    """Run the command on `bind` (tests), or on `DATABASE_URL` with the app's JSON logging;
    returns the exit status."""
    args = _parse_args(argv)
    discover_models()
    if bind is not None:
        return _report(args, bind)
    settings = get_settings()
    configure_logging(settings)
    engine = make_engine(settings.database_url)
    try:
        return _report(args, engine)
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
