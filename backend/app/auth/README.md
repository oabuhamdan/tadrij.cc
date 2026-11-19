# auth

Accounts and sessions (roadmap item 3, screen P12). Feature 1 `sign-up` (create an account and stay signed in) and feature 2 `sign-in` (sign in, sign out and come back) are built; `GET /api/viewer` (feature `site`) resolves the session through `service.viewer_for`.

| Endpoint | Access | Response |
|---|---|---|
| `POST /api/auth/sign-up` | public, CSRF, rate limit `sign-up` per address at `AUTH_ATTEMPTS_PER_MINUTE` | 201 `{"viewer": {"display_name", "panels": ["student"]}}` plus the `masar_session` cookie; 422 `validation_error` with `fields.<name>` = `missing` / `too_short` / `too_long` / `invalid_format` / `invalid`; 409 `account_exists`; 429 `rate_limited` (`Retry-After`); 403 `csrf_failed`. |
| `POST /api/auth/sign-in` | public, CSRF, rate limit `sign-in` per address at `AUTH_ATTEMPTS_PER_MINUTE`, then `sign-in-email` per email at `SIGN_IN_PER_EMAIL_PER_MINUTE` | 200 `{"viewer": …}` plus a new `masar_session` cookie; 401 `invalid_credentials` "Email or password is incorrect."; 422 `validation_error` with `fields.<name>` = `missing` / `too_long` / `invalid_format` (a value that is not a string); 429 `rate_limited`; 403 `csrf_failed`. |
| `POST /api/auth/sign-out` | public, CSRF | 204 always (also when signed out); deletes the session row and clears the cookie (`Max-Age=0`, same attributes). |

Sign-up body (`extra="forbid"`): `display_name` trimmed, 1..80, no control characters, at least one visible character (a name of only zero-width or other invisible characters is `too_short`); `email` normalised (below), 3..254, one `@`, local part 1..64, dotted domain of non-empty labels, no whitespace or control characters; `password` 8..128, never trimmed.

Sign-in body (`extra="forbid"`): `email` normalised, 1..254, no format check (the sign-up policy is not revealed); `password` 1..128, never trimmed. An empty value is `missing`, like an absent one.

Email normalisation (`schemas.normalise_email`, one helper for both forms): trimmed, Unicode NFC, case-folded, then lower-cased (case folding maps Cherokee to upper case and the table checks `email = lower(email)`), so "ΣΣ" and "σσ", "ß" and "ss", composed and decomposed "é" are one account. Lengths are checked on the normalised value.

Tables (migration `202611191227_auth.py`):
- `account`: `id` bigint identity; `email` varchar(254) unique (`uq_account_email`), checked lower-case and 3..254; `display_name` varchar(80), checked not blank; `password_hash` (argon2id PHC string); `created_at`.
- `account_session`: `token_hash` char(64) PK (SHA-256 hex of the cookie token); `account_id` FK `account.id` ON DELETE CASCADE, indexed; `created_at`, `expires_at` (checked after `created_at`).

Cookie `masar_session`: 32 random url-safe bytes, `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` outside development, `Max-Age` 30 days. The session lives 30 days from creation on the app clock (not sliding); at `expires_at` it is expired.

Rules:
- One email is one account however it is typed (stored normalised as above). A taken email gives 409, also for two racing sign-ups (`ON CONFLICT DO NOTHING`).
- Passwords are stored only as argon2id hashes (`argon2-cffi` defaults, RFC 9106).
- The token is never stored; signing up or in ends the session the browser's cookie named and issues a new one. Signing in also deletes the account's expired sessions and replaces a hash made with weaker argon2 parameters than today's defaults.
- Generic auth errors (roadmap Decisions): an unknown email and a wrong password get the same 401 body, and an unknown email still runs one argon2 verify against a per-process dummy hash, so timing does not tell them apart.
- Login throttling (roadmap Decisions): per client address (bucket `sign-in`, counted before validation) and per normalised email (bucket `sign-in-email`, HMAC-keyed, counted before the password check, successes included), so guessing one account's password from many addresses is limited too.
- A missing, malformed (not url-safe or over 128 chars), unknown or expired cookie reads as a visitor; the lookup is one query.
- Every account has the `student` panel (design note `s_panels`, ADR 0005).
- Responses carry only `viewer` (no id, email, hash or token). Any response that sets a cookie is `Cache-Control: no-store` (core security headers).
- Logs: `auth.sign_up outcome=created account_id=<id>` or `outcome=exists`; `auth.sign_in outcome=succeeded account_id=<id>` / `failed` / `throttled`; `auth.sign_out`; never an email, name, password or token.

Module interface: `passwords.hash_password(plain)`, `passwords.verify_password(hash, plain)`, `passwords.needs_rehash(hash)`, `passwords.dummy_hash()`; `sessions.start(db, account_id, request, response, settings)`, `sessions.account_for(db, request)`, `sessions.end(db, request, response)`, `sessions.end_expired(db, account_id)`; `service.sign_up(db, form, request, response, settings) -> Viewer`, `service.sign_in(db, form, request, response, settings) -> Viewer`, `service.sign_out(db, request, response)`, `service.limit_sign_in_by_address(request, settings)`, `service.viewer_for(request, db) -> Viewer | None`, `service.panels_for(account)`.

Files: `models.py`, `passwords.py`, `sessions.py`, `schemas.py` (`SignUpForm`, `SignInForm`, `normalise_email`), `service.py`, `router.py`. Tests: `tests/test_auth_sign_up.py`, `tests/test_auth_sign_in.py`.
