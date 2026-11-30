"""One default rate limit for signed-in writes (SEC-05, `docs/security-review.md`).

`limit_account_writes` is an app-level dependency (see `app_factory`): every POST, PUT, PATCH
and DELETE from a signed-in browser counts one hit against its account in the shared
`account-writes` bucket, at `RATE_LIMIT_ACCOUNT_WRITES_PER_MINUTE`. Over it the request is
429 `rate_limited`. Reads and signed-out requests are not counted here (public writes carry
their own per-address limits). The counting is `core/rate_limit`; the key is the account id.
"""

from fastapi import Request

from app.auth import sessions
from app.core.csrf import CHECKED_METHODS
from app.core.db import SessionDep
from app.core.rate_limit import enforce_limit
from app.core.settings import Settings

BUCKET = "account-writes"


def limit_account_writes(request: Request, db: SessionDep) -> None:
    """Count one write by the signed-in account; 429 `rate_limited` over the limit."""
    if request.method not in CHECKED_METHODS:
        return
    account = sessions.account_for(db, request)
    if account is None:
        return
    settings: Settings = request.app.state.settings
    enforce_limit(
        request, BUCKET, f"account:{account.id}", settings.rate_limit_account_writes_per_minute
    )
