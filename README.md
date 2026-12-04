# Masar (مسار)

A learning platform built around illustrated roadmaps, in Arabic and English with full right-to-left layout. Visitors browse paths, courses, live trainings and trainers; learners follow a path at a chosen depth and track progress; trainers curate the paths they own and review contributions; platform staff oversee everything.

Stack: FastAPI, SQLAlchemy and Alembic on Postgres 16; React, Vite and TypeScript; Playwright and pytest for tests.

## Design
The designs are not in this repo. They are read from the published canvas: https://claude.ai/artifact/1AT7WjaeHpCpwztak2bgfY (open it, use the pages menu, press Play to click through). `docs/design.md` maps each screen code to its file and summarises tokens and behaviour. The domain glossary is `CONTEXT.md`; architecture decisions are in `docs/adr/`.

## Prerequisites
Docker (runs Postgres), Python 3.12 or newer, Node.js with npm, Google Chrome (end-to-end tests drive the installed Chrome).

## Run it
```
make setup   # copies .env.example to .env if missing, starts the database, installs, migrates, seeds
make dev     # API on http://127.0.0.1:8100, web app on http://127.0.0.1:5273 (Ctrl-C stops both)
```
Every check exits non-zero on failure and takes `SLOT=<n>` (0 to 4), which isolates the test databases and ports so several checkouts can run checks at once:
- `make check-backend`: ruff, ruff format, mypy strict, pytest on a throw-away database.
- `make check-frontend`: ESLint, Stylelint, `tsc`, Vitest, `vite build`, API-types drift check.
- `make e2e`: Playwright on the installed Chrome, against its own API, database and production build.
- `make check`: all three, stopping at the first failure. `make audit` audits Python and npm dependencies.
- `make gen-api` regenerates `frontend/src/api/schema.ts` after any API change; `make env` adds settings that `.env.example` gained; `make db-reset` rebuilds the dev database.

First admin in production: `cd backend && .venv/bin/python -m app.auth.create_admin --email <e> --name <n>` (password asked twice without echo, never in a file); add `--existing` to promote an account that already exists, which asks its current password (see `backend/app/auth/README.md`).

Production: one `docker-compose.yml` at the repo root (database for development, the whole stack in production), configured only through `.env`; see `deploy/README.md`. `make deploy-check` validates and builds it. CI (`.github/workflows/ci.yml`) runs setup, check, audit and deploy-check on every push and pull request.

## Layout
- `backend/`: FastAPI service, migrations and seed, API `Dockerfile`; one folder per feature in `backend/app/<feature>/`
- `frontend/`: React and TypeScript web app, one folder per feature in `frontend/src/features/<feature>/`, Playwright suite in `frontend/e2e/`, web `Dockerfile` and `nginx/`
- `deploy/`: production env template, backup and restore scripts, deploy guide; `.github/workflows/`: CI
- `docs/`: `design.md`, security review, architecture decisions in `adr/`

## Contributing
Open an issue or pull request. Run `make check` before you push; a failing test gets its code fixed, never its assertion loosened. Keep diffs small: no drive-by formatting or renames outside the feature you change. Shared code (`backend/app/core/`, `frontend/src/{api,clock,i18n,design-system}/`) takes small additive changes only. Commits use Conventional Commits (`feat(roadmaps): add roadmaps list API`, imperative, at most 72 characters, the feature as scope). Migrations are one file per feature, named `<UTC yyyymmddHHMM>_<slug>.py`, reversible, with a single Alembic head.

Frontend rules: time only through `useNow`/`useToday`-style hooks in `src/clock/` (lint forbids `Date.now()` and `new Date()` elsewhere); all HTTP goes through `src/api/client.ts`, which throws `ApiError {status, code, message, fields}`; CSS only through design tokens and logical properties (no hex outside the tokens file, no `left`/`right`/`margin-left`).

### Production and security
- **Config and secrets:** all config from environment variables read in one settings module; no secret, key or password in code, tests, seeds or logs; `.env.example` lists every key with a safe dev value; the app refuses to start in production with a dev default secret.
- **Auth and access:** argon2id passwords; server-side sessions in HttpOnly, Secure (outside dev), SameSite=Lax cookies; CSRF protection on state-changing routes; generic auth errors; login and sign-up throttling; authorization on every route by role and ownership (deny by default), tested for the forbidden and the signed-out case; IDs from the URL never trusted for ownership.
- **Input and output:** every request body, query and path parameter validated server-side with explicit limits (length, range, enum); ORM or parameterised SQL only; user text rendered as text (no `dangerouslySetInnerHTML`; rich text only through a sanitiser allowlist); URLs the user supplies must be `https` and pass an allowlist or scheme check before being stored or linked; responses never include fields the caller may not see (password hashes, other users' email, review notes of others).
- **Transport and headers:** security headers (CSP with `img-src`/`media-src` limited to the media host, `frame-ancestors 'none'`, `X-Content-Type-Options`, `Referrer-Policy`, HSTS in production); CORS limited to configured origins; request size limits; rate limits on public write endpoints (contact, sign-up, contribute).
- **Reliability:** database constraints and transactions for every invariant; idempotent migrations that are reversible; no N+1 queries, indexes on every filter and join column used; pagination on every list; timeouts on every outbound call; errors through the `{code, message, fields}` envelope with no stack traces or internals; structured logs with a request id and no personal data; `GET /api/health`.
- **Frontend:** no secrets in the bundle; loading, empty and error state on every data view; keyboard and screen-reader semantics; no dependency added without need (check its maintenance and licence; `npm audit` and `pip-audit` show no high or critical issue).

### Media
No image, video, font file or other binary is stored in this repo or in the database, and there is no upload pipeline. Media is referenced by URL and served by a third party (an S3 bucket behind a CDN, YouTube or Vimeo for video, or any CDN).
- One setting, `MEDIA_BASE_URL` (and `MEDIA_ALLOWED_HOSTS`, a comma list for embeds such as `www.youtube-nocookie.com`). The database stores a media key or an absolute `https` URL; a single backend helper turns a key into a full URL; the frontend only receives full URLs.
- URLs that users or owners type (resource links, community links, course covers) pass the same https and allowlist check as other user URLs; embeds use the provider's privacy-friendly domain, `loading="lazy"`, and a sandboxed iframe.
- The CSP and the e2e "no foreign hosts" check are configured from those settings. The design's `Avatar` and `Thumb` illustrations stay generated markup (SVG in code), which is not media. App fonts are the one exception: self-hosted woff2 files in the frontend bundle.

### Readable code
- Small modules with one job, named for the glossary term in `CONTEXT.md` (`level`, `target_depth`, `contribution`), not for the mechanism. Layers stay visible: router (HTTP only), service (rules), data access; page component, feature component, hook, API call.
- Plain over clever: early returns, no deep nesting, no abstractions for a single use. A function fits on one screen; a file has one reason to change.
- Every public function, router and component has a one-line docstring or comment saying what it decides and why when that is not obvious. No commented-out code, no debug output.
- Each feature folder has a short `README.md` (what it does, its endpoints and routes, its tables, the rules it enforces); keep it true when you change the feature.
- Types everywhere (mypy strict on the backend, TypeScript strict on the frontend); no `any`, no untyped dicts crossing a module boundary.

### Tests
Enough, not many: each behaviour is tested once, at the highest seam.
- Backend: pytest against the HTTP API with a throw-away Postgres; one test per criterion plus the boundary values. Tests exercise behavior through the API, never private helpers or mocks of our own code.
- Frontend: a handful of Playwright journeys per feature, in English and Arabic (RTL); Vitest only for non-trivial pure logic (depth and progress maths, countdown states).
