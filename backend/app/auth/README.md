# auth

Accounts and sessions (roadmap item 3, screen P12). Feature 1 `sign-up` is built: create an account and stay signed in; `GET /api/viewer` (feature `site`) resolves the session through `service.viewer_for`.

| Endpoint | Access | Response |
|---|---|---|
| `POST /api/auth/sign-up` | public, CSRF, rate limit `sign-up` per address at `AUTH_ATTEMPTS_PER_MINUTE` | 201 `{"viewer": {"display_name", "panels": ["student"]}}` plus the `masar_session` cookie; 422 `validation_error` with `fields.<name>` = `missing` / `too_short` / `too_long` / `invalid_format` / `invalid`; 409 `account_exists`; 429 `rate_limited` (`Retry-After`); 403 `csrf_failed`. |

Body (`extra="forbid"`): `display_name` trimmed, 1..80, no control characters; `email` trimmed and lower-cased, 3..254, one `@`, local part 1..64, dotted domain of non-empty labels, no whitespace or control characters; `password` 8..128, never trimmed.

Tables (migration `202611191227_auth.py`):
- `account`: `id` bigint identity; `email` varchar(254) unique (`uq_account_email`), checked lower-case and 3..254; `display_name` varchar(80), checked not blank; `password_hash` (argon2id PHC string); `created_at`.
- `account_session`: `token_hash` char(64) PK (SHA-256 hex of the cookie token); `account_id` FK `account.id` ON DELETE CASCADE, indexed; `created_at`, `expires_at` (checked after `created_at`).

Cookie `masar_session`: 32 random url-safe bytes, `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` outside development, `Max-Age` 30 days. The session lives 30 days from creation on the app clock (not sliding); at `expires_at` it is expired.

Rules:
- One email is one account however it is typed (stored trimmed and lower-cased). A taken email gives 409, also for two racing sign-ups (`ON CONFLICT DO NOTHING`).
- Passwords are stored only as argon2id hashes (`argon2-cffi` defaults, RFC 9106).
- The token is never stored; signing up ends the session the browser's cookie named and issues a new one.
- A missing, malformed (not url-safe or over 128 chars), unknown or expired cookie reads as a visitor; the lookup is one query.
- Every account has the `student` panel (design note `s_panels`, ADR 0005).
- Responses carry only `viewer` (no id, email, hash or token). Any response that sets a cookie is `Cache-Control: no-store` (core security headers).
- Logs: `auth.sign_up outcome=created account_id=<id>` or `outcome=exists`; never an email, name, password or token.

Module interface: `passwords.hash_password(plain)`; `sessions.start(db, account_id, request, response, settings)`, `sessions.account_for(db, request)`; `service.sign_up(db, form, request, response, settings) -> Viewer`, `service.viewer_for(request, db) -> Viewer | None`, `service.panels_for(account)`.

Files: `models.py`, `passwords.py`, `sessions.py`, `schemas.py` (`SignUpForm`), `service.py`, `router.py`. Tests: `tests/test_auth_sign_up.py`.
