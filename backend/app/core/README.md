# core (shared, owned by roadmap items 1 and 2)

The platform every feature plugs into. Later items extend it only additively (CLAUDE.md "Parallel work").

| Module | Job |
|---|---|
| `settings.py` | `Settings` (every env key, see `.env.example`), `get_settings()`, `ensure_safe_for_production()`. The only reader of the environment. Mail keys (`MAIL_*`, `SMTP_*`) belong to the `contact` feature. |
| `app_factory.py` | `create_app(settings, extra_routers=())`: production checks, app clock, media settings, logging, error handlers, the middleware pipeline, the CSRF router and discovered routers under `/api`, access-policy check. `extra_routers` is for tests. Docs (`/docs`, `/redoc`, `/openapi.json`) only outside production. |
| `discovery.py` | `discover_routers()`, `discover_models()`, `discover_seeds()`: scan `app/<feature>/` for `router.py` (`router: APIRouter`), `models.py`, `seed.py` (`seed(session)`, optional `DEPENDS_ON`). No central list. |
| `seeding.py` | `run_seeds(bind)`: seeds in dependency order (ties by name), one transaction each. `python -m app.seed`. |
| `access.py` | Deny by default. `@access_policy` marks a dependency as a policy; `public` is the only one so far (item 3 adds role policies). The factory refuses to start when a route has none, naming it. Declare routes directly on the feature router (nested `include_router` is refused). |
| `errors.py` | `ApiError(status, code, message, fields)` and the handlers that turn every failure into `{code, message, fields}`. Validation reasons: `missing`, `too_short`, `too_long`, `out_of_range`, `invalid_choice`, `invalid_format`, `invalid_url`, `invalid`. Unhandled errors: 500 `internal_error` (rendered by `UnhandledErrorMiddleware` inside the pipeline), database `OperationalError`: 503. Malformed JSON: `fields: {"body": "invalid_format"}`. Details only in the log, via `describe_failure` (exception types, SQLSTATE, SQL text and frames; never exception messages, which can echo personal data). |
| `db.py` | `Base` (constraint naming convention), `make_engine` (5 s connect and statement timeouts, bound parameters hidden from errors), `get_session` / `SessionDep` (commit on success, roll back on error, before the response is sent). |
| `models.py` | Core tables: `rate_limit_counter` (rate limit, spec feature 2). |
| `clock.py` | The app clock: `now()`, `is_frozen()`, `zone()`, `today()`. `MASAR_NOW` freezes it. The only module allowed to read the system clock (ruff `banned-api`). |
| `pagination.py` | `PageParams` (`limit` 1..100 default 20, `offset` 0..10000 default 0; use `Annotated[PageParams, Depends()]`) and `Page[T]` (`items`, `total`, `limit`, `offset`). |
| `db_admin.py` | `recreate_database` / `ensure_database` guarded by name prefix; `python -m app.core.db_admin {ensure,recreate}` on `DATABASE_URL`. |
| `middleware.py` | `install_middleware(app, settings, prefix)`: the request pipeline in order, outermost first: `request_id`, `security_headers`, `cors`, the unhandled-error catcher (`errors.UnhandledErrorMiddleware`), `request_size`, `csrf`. Every envelope made inside carries the headers and the request id. |
| `request_id.py` | Keeps an incoming `X-Request-ID` matching `[A-Za-z0-9-]{8,64}`, else a UUID4; echoes it; writes one access line per request (`method`, `route` template, `status`, `duration_ms`; never the raw path, query, address, cookies or body). |
| `logs.py` | `configure_logging(settings)` (called by the factory): JSON lines on stdout (`ts` from the app clock, `level`, `logger`, `msg`, `request_id`); exceptions rendered by `describe_failure`, never by message; uvicorn's loggers routed through it and its access log (address, query string) off; HTTP client loggers at WARNING. `current_request_id()`. |
| `security_headers.py` | CSP `default-src 'none'`, nosniff, referrer policy, `X-Frame-Options`, COOP, Permissions-Policy, `Cache-Control: no-store` on every response unless the route sets its own (`GET /api/site`) and the response sets no cookie (a cookie-setting response is always `no-store`); HSTS in production. `/docs` and `/redoc` (never in production) skip the CSP so they load. |
| `cors.py` | Only `CORS_ORIGINS`, with credentials; methods GET, POST, PUT, PATCH, DELETE; headers `Content-Type`, `X-CSRF-Token`, `X-Request-ID`. An unlisted origin gets no CORS header (its preflight: 403 `forbidden`). |
| `request_size.py` | Bodies over `MAX_REQUEST_BYTES` (declared or streamed) are 413 `payload_too_large`. |
| `csrf.py` | `GET /api/csrf` (public) returns `{token}` and sets the `masar_csrf` cookie (Lax, `Path=/`, Secure outside development, readable by the client; a still-valid token is kept). Every POST, PUT, PATCH, DELETE needs `X-CSRF-Token` equal to the cookie and signed with `SECRET_KEY`, and an `Origin`, when sent, in `CORS_ORIGINS` or the request's own; else 403 `csrf_failed`. The frontend client fetches the token once and sends it on every write. |
| `rate_limit.py` | `Depends(rate_limit("contact", per_minute=5))` on a route (default `RATE_LIMIT_WRITES_PER_MINUTE`; optional `key=` for another client key, e.g. login). One upsert per request into `rate_limit_counter`, committed on its own connection; over the limit: 429 `rate_limited` with `Retry-After`. Client key: HMAC of the address (socket, or last `X-Forwarded-For` hop when `TRUST_PROXY_HEADERS`). Day-old rows are deleted at most once a minute per process. |
| `i18n.py` | `Localized` (`{ar, en}`, `extra="forbid"`): a bilingual text in a response; reused by every feature with bilingual content. |
| `media.py` | `media_url(stored)` (key -> `MEDIA_BASE_URL/key`; https URL on a media host unchanged; else `InvalidMediaError`, value never logged). `validate_user_url(url, allowed_hosts=None)` (https, host, no user-info, no IP or single-label host, at most 2048). Schema types: `link: HttpsUrl`, `video: Annotated[HttpsUrl, AllowedHostUrl("player.vimeo.com")]` (422 `fields.<name> = invalid_url`). `embed_url_allowed(url)` (https on `MEDIA_ALLOWED_HOSTS`). |
| `openapi.py` | `python -m app.core.openapi [OUT]`: the OpenAPI document without a server (`make gen-api`). |

## Adding a feature
- `app/<feature>/router.py` with `router = APIRouter(dependencies=[Depends(<policy>)])` or a policy per route; it is mounted under `/api`.
- `app/<feature>/models.py` subclassing `app.core.db.Base`; one migration `migrations/versions/<UTC yyyymmddHHMM>_<slug>.py`:
  `cd backend && .venv/bin/alembic revision -m "<slug>" --rev-id "$(date -u +%Y%m%d%H%M)_<slug>"`; its `down_revision` is the single head.
- `app/<feature>/seed.py` with `seed(session) -> None` that upserts on natural keys, and `DEPENDS_ON = ("<other feature>",)` when it needs another seed's rows.
- Lists take `PageParams` and return `Page[T]`; errors raise `ApiError`; time comes from `app.core.clock`.
- Public write routes add `Depends(rate_limit("<bucket>"))`; user-typed URLs use `HttpsUrl`; stored media goes out through `media_url`. Never log a value a user typed.

## Tests
`tests/conftest.py`: `masar_test_<SLOT>` recreated, migrated and seeded once per run (any other name is refused); each test runs in a rolled-back transaction. Fixtures: `client`, `app_factory(extra_routers=[...], **settings)`, `db_session`, `connection`; helpers `client_for(app, client=(address, port))` (https, so the Secure CSRF cookie is sent) and `with_csrf(client)` (fetches a token and sends it on every request). Rate-limit counters commit on their own connection, so a test that hits a limited route deletes its buckets (see `tests/test_rate_limit.py`). `tests/test_session.py` alone runs the real `get_session` (its rows really commit and are deleted by its fixture). The clock is frozen at 2026-10-20T17:00:00+03:00 (ADR 0004).
