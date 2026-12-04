# Deploy guide

This guide takes an operator who has never seen the repo from an empty Linux server to a running, backed-up site.

The production stack in `docker-compose.yml` (repo root, also used in development): `db` (Postgres 16, named volume, no published
port), `migrate` (the API image, one-shot `alembic upgrade head`), `api` (uvicorn, no published
port) and `web` (nginx: the built web app, `/api/` proxied to `api`). Only `web` publishes a
port (`WEB_PUBLIC_PORT`, default 8080); put your TLS proxy or load balancer in front of it.

## Prerequisites
- A Linux host with Docker Engine and the Compose plugin (`docker compose version` works), `git`, `curl` and `openssl`.
- A domain name pointing at the host, with ports 80 and 443 open, and a TLS proxy (see "TLS").
- An SMTP relay you control (see "SMTP relay"), a media CDN and a contact inbox.

## Build and run (first deploy)
```
cp deploy/.env.example .env      # then replace every CHANGE ME value
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8080/api/health
```
The placeholders in `.env.example` are refused on purpose: with them, `migrate` exits with
`Refusing to start in production: <KEY> ...` and nothing else starts. Generate secrets with
`openssl rand -hex 32` (URL-safe and free of `$`, which compose would interpolate).

Stop with `docker compose down` (add `-v` only to delete the
database volume). `make deploy-check` validates this file, builds both images and tests the
rendered nginx config.

## What the images do
- `backend/Dockerfile`: Python 3.12 slim, runtime dependencies only, user `tadrij` (uid 10001),
  `uvicorn --proxy-headers`, workers from `WEB_CONCURRENCY` (`WEB_CONCURRENCY`), healthcheck on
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

Accepted today: none (`npm audit` reports no advisory).

## Client address
nginx sends the address it sees as `X-Forwarded-For`, which the API uses for rate limits
(`TRUST_PROXY_HEADERS=true`). Behind a proxy, set `REAL_IP_FROM` to the proxy's CIDRs so
nginx takes the client address from that proxy's `X-Forwarded-For`.

Seeds (design sample data) are never run in production.

## Settings reference
Every key of `deploy/.env.example`; the file is the source, the guide only explains it. Keys
marked *CHANGE ME* are refused in production while they keep the placeholder.

| Key | Meaning |
|---|---|
| `POSTGRES_USER`, `POSTGRES_DB` | Database role and name used by the `db` and API services. |
| `POSTGRES_PASSWORD` | *CHANGE ME.* Database password; the dev value is refused. |
| `DATABASE_URL` | *CHANGE ME.* Connection string of the API; repeats the three `POSTGRES_` values, host `db`. |
| `APP_ENV` | `production`. |
| `APP_NOW`, `DEMO_INVITATION_TOKEN` | Leave empty: real clock, no demo invitation. |
| `MAIL_BACKEND` | `smtp`. |
| `TRUST_PROXY_HEADERS` | `true`: the API trusts the `X-Forwarded-For` nginx in `web` writes. |
| `API_UPSTREAM` | Where nginx in `web` finds the API (`api:8000`). |
| `SECRET_KEY` | *CHANGE ME.* At least 32 random characters; signs CSRF tokens and rate-limit keys. |
| `CORS_ORIGINS` | *CHANGE ME.* Public https origin(s) of the site, comma separated. |
| `MEDIA_BASE_URL` | https base of your media CDN; stored media keys resolve against it. |
| `MEDIA_ALLOWED_HOSTS` | Comma list of embed and CDN hosts; the web server's CSP allows media from exactly these. |
| `CONTACT_EMAIL` | *CHANGE ME.* Real inbox shown in the footer and receiving Contact Us mail; example domains are refused. |
| `SMTP_HOST`, `MAIL_FROM` | *CHANGE ME.* Relay host and a sender address the relay accepts. Empty `SMTP_HOST` keeps the site up, but Contact Us and invitations answer 503 until it is set. |
| `SMTP_PORT`, `SMTP_SECURITY` | `587` with `starttls`, or `465` with `tls`; never `none`. |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | Relay login; empty when the relay needs none. |
| `SMTP_TIMEOUT_SECONDS` | Timeout for each mail delivery. |
| `PUBLIC_BASE_URL` | *CHANGE ME.* https origin invitation emails link to. |
| `BRAND_NAME_AR`, `BRAND_NAME_EN` | The brand in page titles, share cards, the favicon and structured data (1 to 40 characters). |
| `BRAND_TAGLINE_AR`, `BRAND_TAGLINE_EN` | One-line tagline of the home page and its description (up to 160 characters). |
| `BRAND_MARK` | One or two characters drawn in the brand colour as the favicon. |
| `OG_FONT_PATH` | Font file for share previews and PNG icons; the API image installs DejaVu Sans Bold there. The API refuses to start in production without the file. |
| `GOOGLE_SITE_VERIFICATION`, `BING_SITE_VERIFICATION` | Search console tokens (letters, digits, `_`, `-`); a non-empty one adds its meta tag to the two home pages only. |
| `WEB_SHELL_URL` | Where the API reads the built app shell to fill each public page (default `http://web:8080/index.html`, the web container on the internal network). |
| `LEGAL_REVIEWED` | `true` once a lawyer has reviewed the Privacy and Terms texts; the site says so only then. |
| `GA_MEASUREMENT_ID` | Google Analytics 4 ID (`G-` and capitals or digits). Empty (the default) means no analytics and no Google host in the CSP; set, the web server's CSP allows Google's analytics hosts and the site shows its consent banner. A malformed value stops the API and the web container from starting. |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google sign-in (ADR 0016). Both empty (the default) hides the "Continue with Google" button; both set turns it on; only one set stops the API. Manual steps: in Google Cloud Console create a project, configure the OAuth consent screen, create an OAuth client of type *Web application*, add the authorised redirect URI `<PUBLIC_BASE_URL>/api/auth/google/callback` (and the same path on `http://localhost:5273` for development), then put the client ID and secret here. |
| `APP_TZ` | Platform time zone (default `Asia/Amman`). |
| `MAX_REQUEST_BYTES` | Request body limit, 1024 to 10485760; the API and nginx share it. |
| `RATE_LIMIT_WRITES_PER_MINUTE` | Public write requests per client address per minute. |
| `RATE_LIMIT_ACCOUNT_WRITES_PER_MINUTE` | Writes per signed-in account per minute across all routes (1 to 1000, default 60). Over the limit the API answers 429 `rate_limited` with `Retry-After`. |
| `AUTH_ATTEMPTS_PER_MINUTE` | Sign-in and sign-up attempts per client address per minute. |
| `SIGN_IN_PER_EMAIL_PER_MINUTE` | Sign-in attempts per email per minute, from any address. |
| `DEMO_ACCOUNT_PASSWORD` | Unused in production (no demo accounts are seeded); leave as is. |
| `LOG_LEVEL` | `INFO` by default. |
| `WEB_CONCURRENCY` | uvicorn worker processes. |
| `WEB_PUBLIC_PORT` | Host port `web` is published on (default 8080). |
| `WEB_BIND_ADDRESS` | Host address that port binds to (default `127.0.0.1`, reachable only by a proxy on the same host). |
| `REAL_IP_FROM` | Proxy CIDRs, see "Client address". |

Backup settings are not in `.env`: they are environment variables of `deploy/backup.sh`
(`BACKUP_DIR`, `BACKUP_KEEP`), described under "Backups". Check your file before starting:
```
docker compose config --quiet
```
It prints nothing when valid and names the missing `.env` key otherwise.

## First admin
No account exists after the first deploy. Create the admin on the server; the password is typed
without echo (twice) and never lands in a file or the shell history:
```
docker compose run --rm api python -m app.auth.create_admin --email you@your-domain.example --name "Your Name"
```
If that email already signed up, add `--existing` and type that account's current password.
Exit status 0 means the admin can sign in.

## SMTP relay
Contact Us and invitation emails go through `SMTP_HOST` (`MAIL_BACKEND` is `smtp`). Use a transactional relay, put SPF and DKIM on the domain of `MAIL_FROM`,
and use port 587 with `starttls` (or 465 with `tls`). Delivery uses `SMTP_TIMEOUT_SECONDS`, so
a slow relay cannot hang a request. Test by sending a message through the Contact page and
checking the `CONTACT_EMAIL` inbox.

## TLS
`web` speaks plain HTTP on `WEB_PUBLIC_PORT`; terminate TLS in a proxy on the same host and set
`REAL_IP_FROM` to that proxy's address (`127.0.0.1/32` when it runs on the host or `172.16.0.0/12`
for Docker bridge traffic) so rate limits see the visitor, not the proxy. `.env` sets
`TRUST_PROXY_HEADERS=true` for the API because nginx in `web` already rewrites
`X-Forwarded-For`. Both examples use the example domain `tadrij.example.org`.

Caddy (automatic certificates), `/etc/caddy/Caddyfile`:
```
tadrij.example.org {
    reverse_proxy 127.0.0.1:8080
}
```
nginx with certbot, `/etc/nginx/conf.d/tadrij.conf` after `certbot --nginx -d tadrij.example.org`:
```
server {
    listen 80;
    server_name tadrij.example.org;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name tadrij.example.org;
    # certbot adds ssl_certificate and ssl_certificate_key here
    client_max_body_size 1m;
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto https;
    }
}
```
Session cookies are `Secure` in production, so sign-in only works over https.
Set `CORS_ORIGINS` and `PUBLIC_BASE_URL` to `https://tadrij.example.org`, then check
`curl -fsS https://tadrij.example.org/api/health`.

## Search visibility
Public pages are real HTML: the web server asks the API for the page at the same address
(`/api/seo/page/...`), and serves the plain app shell if the API cannot answer, so the site
works either way. Check a page, its status and its crawl files from any machine:
```
curl -s https://tadrij.example.org/roadmaps/web-development | head -40
curl -I https://tadrij.example.org/roadmaps/not-a-path
curl -s https://tadrij.example.org/robots.txt
curl -s https://tadrij.example.org/sitemap.xml | head
```
The first shows the `<title>`, canonical, `hreflang` links, Open Graph tags and the topics in
the body; the second answers `404` with `X-Robots-Tag: noindex` (a draft path answers `410`).
English lives under `/en/`. An owner's edit reaches crawlers within 30 seconds. After the first
deploy, and whenever `PUBLIC_BASE_URL` changes, add the site in Google Search Console and Bing
Webmaster Tools (the verification tokens above), submit `https://tadrij.example.org/sitemap.xml`
in both, and resubmit it after a large content change.

## Logs and health
- `GET /api/health` answers 200 when the API and database are up (also the container healthcheck).
- `docker compose ps` shows service state; `logs -f api` and
  `logs -f web` follow the structured JSON logs. Each line carries a request id; send
  `X-Request-ID` to trace a request across the proxy. Logs hold no personal data or secrets.
- `LOG_LEVEL` raises or lowers detail; restart with `up -d` after changing `.env`.

## Backups
`deploy/backup.sh` dumps the live database (custom format, mode 0600) into `BACKUP_DIR`
(default `deploy/backups`, gitignored, directory mode 0700) as `tadrij-<UTC timestamp>.dump`
and keeps the newest `BACKUP_KEEP` dumps (default 14, a positive integer). A failed run leaves
no partial file. It runs inside the `db` container, so no password is passed anywhere.
Schedule it daily with cron, then copy the directory off the host:
```
17 2 * * * cd /srv/tadrij && BACKUP_DIR=/var/backups/tadrij BACKUP_KEEP=14 deploy/backup.sh >> /var/log/tadrij-backup.log 2>&1
```
A backup that was never restored is a hope, not a backup. Run the drill monthly:
```
deploy/restore.sh /var/backups/tadrij/<file>.dump --into tadrij_drill
```
It restores into a new scratch database and prints `restored into new database tadrij_drill`;
inspect it, then drop it with
`docker compose exec db sh -c 'dropdb -U "$POSTGRES_USER" tadrij_drill'`.
Developers can prove the round trip on the dev database with `make backup-check`.

Restore over the live database (data loss since the dump):
```
deploy/restore.sh /var/backups/tadrij/<file>.dump --over-live --yes
```
It first takes a safety backup (and stops if that fails), stops `api`, restores in one
transaction and restarts `api`.

## Upgrade
```
git pull
deploy/backup.sh
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8080/api/health
```
`migrate` runs `alembic upgrade head` before `api` starts; a failed migration keeps the new
`api` from starting. Read the commit log for settings added to `deploy/.env.example` and copy
them into `.env` (defaults apply when a key is missing, except the CHANGE ME ones).

## Rollback
Migrations are reversible, but the safe rollback is the backup taken before the upgrade:
```
git checkout <previous-tag-or-commit>
docker compose up -d --build --wait
deploy/restore.sh /var/backups/tadrij/<file-before-upgrade>.dump --over-live --yes
```
Skip the restore step when the upgrade ran no migration.

## Pre-launch checklist
- [ ] `.env` has no CHANGE ME placeholder; secrets from `openssl rand -hex 32`; file not in git.
- [ ] `docker compose config --quiet` prints nothing.
- [ ] `/api/health` answers 200 through the public https address; HTTP redirects to https.
- [ ] First admin created; sign-in works; a Contact Us message reaches `CONTACT_EMAIL`.
- [ ] `REAL_IP_FROM` set to the proxy; the proxy overwrites `X-Forwarded-For`.
- [ ] Backup cron installed, one dump copied off the host, restore drill run once.
- [ ] `make audit` clean.
