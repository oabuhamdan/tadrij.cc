# core (shared, owned by roadmap items 1 and 2)

The platform every feature plugs into. Later items extend it only additively (CLAUDE.md "Parallel work").

| Module | Job |
|---|---|
| `settings.py` | `Settings` (every env key, see `.env.example`), `get_settings()`, `ensure_safe_for_production()`. The only reader of the environment. |
| `app_factory.py` | `create_app(settings, extra_routers=())`: production checks, app clock, error handlers, discovered routers under `/api`, access-policy check. `extra_routers` is for tests. Docs (`/docs`, `/redoc`, `/openapi.json`) only outside production. |
| `discovery.py` | `discover_routers()`, `discover_models()`, `discover_seeds()`: scan `app/<feature>/` for `router.py` (`router: APIRouter`), `models.py`, `seed.py` (`seed(session)`, optional `DEPENDS_ON`). No central list. |
| `seeding.py` | `run_seeds(bind)`: seeds in dependency order (ties by name), one transaction each. `python -m app.seed`. |
| `access.py` | Deny by default. `@access_policy` marks a dependency as a policy; `public` is the only one so far (item 3 adds role policies). The factory refuses to start when a route has none, naming it. Declare routes directly on the feature router (nested `include_router` is refused). |
| `errors.py` | `ApiError(status, code, message, fields)` and the handlers that turn every failure into `{code, message, fields}`. Validation reasons: `missing`, `too_short`, `too_long`, `out_of_range`, `invalid_choice`, `invalid_format`, `invalid_url`, `invalid`. Unhandled errors: 500 `internal_error`, database `OperationalError`: 503. Details only in the log, via `describe_failure` (exception types, SQLSTATE, SQL text and frames; never exception messages, which can echo personal data). |
| `db.py` | `Base` (constraint naming convention), `make_engine` (5 s connect and statement timeouts, bound parameters hidden from errors), `get_session` / `SessionDep` (commit on success, roll back on error, before the response is sent). |
| `models.py` | Core tables: `rate_limit_counter` (rate limit, spec feature 2). |
| `clock.py` | The app clock: `now()`, `is_frozen()`, `zone()`, `today()`. `MASAR_NOW` freezes it. The only module allowed to read the system clock (ruff `banned-api`). |
| `pagination.py` | `PageParams` (`limit` 1..100 default 20, `offset` 0..10000 default 0; use `Annotated[PageParams, Depends()]`) and `Page[T]` (`items`, `total`, `limit`, `offset`). |
| `db_admin.py` | `recreate_database` / `ensure_database` guarded by name prefix; `python -m app.core.db_admin {ensure,recreate}` on `DATABASE_URL`. |
| `openapi.py` | `python -m app.core.openapi [OUT]`: the OpenAPI document without a server (`make gen-api`). |

## Adding a feature
- `app/<feature>/router.py` with `router = APIRouter(dependencies=[Depends(<policy>)])` or a policy per route; it is mounted under `/api`.
- `app/<feature>/models.py` subclassing `app.core.db.Base`; one migration `migrations/versions/<UTC yyyymmddHHMM>_<slug>.py`:
  `cd backend && .venv/bin/alembic revision -m "<slug>" --rev-id "$(date -u +%Y%m%d%H%M)_<slug>"`; its `down_revision` is the single head.
- `app/<feature>/seed.py` with `seed(session) -> None` that upserts on natural keys, and `DEPENDS_ON = ("<other feature>",)` when it needs another seed's rows.
- Lists take `PageParams` and return `Page[T]`; errors raise `ApiError`; time comes from `app.core.clock`.

## Tests
`tests/conftest.py`: `masar_test_<SLOT>` recreated, migrated and seeded once per run (any other name is refused); each test runs in a rolled-back transaction. Fixtures: `client`, `app_factory(extra_routers=[...], **settings)`, `db_session`, `connection`. `tests/test_session.py` alone runs the real `get_session` (its rows really commit and are deleted by its fixture). The clock is frozen at 2026-10-20T17:00:00+03:00 (ADR 0004).
