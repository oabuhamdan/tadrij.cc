# Deploy (stub; roadmap item 21 completes this guide)

The production stack in `docker-compose.yml`: `db` (Postgres 16, named volume, no published
port), `migrate` (the API image, one-shot `alembic upgrade head`), `api` (uvicorn, no published
port) and `web` (nginx: the built web app, `/api/` proxied to `api`). Only `web` publishes a
port (`WEB_PUBLIC_PORT`, default 8080); put your TLS proxy or load balancer in front of it.

## Build and run
```
cp deploy/.env.example deploy/.env      # then replace every CHANGE ME value
docker compose -f deploy/docker-compose.yml up -d --build --wait
curl -fsS http://127.0.0.1:8080/api/health
```
The placeholders in `.env.example` are refused on purpose: with them, `migrate` exits with
`Refusing to start in production: <KEY> ...` and nothing else starts. Generate secrets with
`openssl rand -hex 32` (URL-safe and free of `$`, which compose would interpolate).

Stop with `docker compose -f deploy/docker-compose.yml down` (add `-v` only to delete the
database volume). `make deploy-check` validates this file, builds both images and tests the
rendered nginx config.

## What the images do
- `backend/Dockerfile`: Python 3.12 slim, runtime dependencies only, user `masar` (uid 10001),
  `uvicorn --proxy-headers`, workers from `API_WORKERS` (`WEB_CONCURRENCY`), healthcheck on
  `/api/health`. Settings come only from the environment; production refuses dev secrets.
- `frontend/Dockerfile`: Node 22 build, `nginx-unprivileged` runtime (uid 101, port 8080).
  `frontend/nginx/entrypoint.sh` renders the config at start: security headers and CSP from
  `MEDIA_BASE_URL` / `MEDIA_ALLOWED_HOSTS` (`nginx/security-headers.sh`, kept equal to
  `csp.config.ts` by `csp.nginx.test.ts`) plus HSTS, `client_max_body_size` from
  `MAX_REQUEST_BYTES`, 15 s API timeouts, SPA history fallback, immutable caching for
  assets found under `/assets/` (a 404 there is `no-store`) and `no-cache` for the shell. nginx's own 413 and 502/503/504 answers use the
  API's `{code, message, fields}` envelope. Access log: JSON lines without client address or
  query string.
- Containers run read-only with a private `/tmp`, all capabilities dropped and
  `no-new-privileges`; the database network is internal.

## Dependency audit and accepted advisories
`make audit` runs `pip-audit` (any known vulnerability fails) and `npm audit`. A high or
critical advisory in a runtime dependency always fails. A high or critical advisory in a
build-only (dev) dependency passes only while `frontend/audit-exceptions.json` lists it with
its package, a reason and a `reviewBy` date at most 180 days ahead; every run prints it as
`ACCEPTED (dev only, review by <date>)`, and it fails after that date. Nothing accepted ships:
the web image runs nginx only.

Accepted today:

| Advisory | Package | Why it is accepted | Review by |
| --- | --- | --- | --- |
| GHSA-fc5q-39xc-vjpf (high, ReDoS) | picomatch <=4.0.7 | build and test tools only (vite, vitest, stylelint, typescript-eslint), on our own glob patterns; no fixed release | 2027-01-31 |

This is a recorded deviation from the `CLAUDE.md` rule "no high or critical issue" (spec
Deviations); the decision on it is the project owner's.

## Client address
nginx sends the address it sees as `X-Forwarded-For`, which the API uses for rate limits
(`TRUST_PROXY_HEADERS=true`). Behind a proxy, set `REAL_IP_FROM` to the proxy's CIDRs so
nginx takes the client address from that proxy's `X-Forwarded-For`.

Not yet covered (item 21): backups and restore, TLS setup examples, upgrades and rollbacks.
Seeds (design sample data) are never run in production.
