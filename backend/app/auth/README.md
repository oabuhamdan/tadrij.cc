# auth

Accounts and sessions (roadmap item 3, screen P12). Feature 1 `sign-up` (create an account and stay signed in), feature 2 `sign-in` (sign in, sign out and come back) and feature 3 `roles` (roles, panels, access policies, demo accounts, the first admin) are built; `GET /api/viewer` (feature `site`) resolves the session through `service.viewer_for`.

| Endpoint | Access | Response |
|---|---|---|
| `POST /api/auth/sign-up` | public, CSRF, rate limit `sign-up` per address at `AUTH_ATTEMPTS_PER_MINUTE` | 201 `{"viewer": {"display_name", "panels": ["student"]}}` plus the `tadrij_session` and a bound `tadrij_csrf` cookie; 422 `validation_error` with `fields.<name>` = `missing` / `too_short` / `too_long` / `invalid_format` / `invalid`; 409 `account_exists`; 429 `rate_limited` (`Retry-After`); 403 `csrf_failed`. |
| `POST /api/auth/sign-in` | public, CSRF, rate limit `sign-in` per address at `AUTH_ATTEMPTS_PER_MINUTE`, then `sign-in-email` per email at `SIGN_IN_PER_EMAIL_PER_MINUTE` | 200 `{"viewer": …}` plus a new `tadrij_session` cookie and a new `tadrij_csrf` cookie bound to it (SEC-02); 401 `invalid_credentials` "Email or password is incorrect."; 422 `validation_error` with `fields.<name>` = `missing` / `too_long` / `invalid_format` (a value that is not a string); 429 `rate_limited`; 403 `csrf_failed`. |
| `POST /api/auth/sign-out` | public, CSRF | 204 always (also when signed out); deletes the session row and clears the cookie (`Max-Age=0`, same attributes) and sets a signed-out `tadrij_csrf` cookie. |

Sign-up body (`extra="forbid"`): `display_name` trimmed, 1..80, no control characters, at least one visible character (a name of only zero-width or other invisible characters is `too_short`); `email` normalised (below), 3..254, one `@`, local part 1..64, dotted domain of non-empty labels, no whitespace or control characters; `password` 8..128, never trimmed.

Sign-in body (`extra="forbid"`): `email` normalised, 1..254, no format check (the sign-up policy is not revealed); `password` 1..128, never trimmed. An empty value is `missing`, like an absent one.

Email normalisation (`schemas.normalise_email`, one helper for both forms): trimmed, Unicode NFC, case-folded, then lower-cased (case folding maps Cherokee to upper case and the table checks `email = lower(email)`), so "ΣΣ" and "σσ", "ß" and "ss", composed and decomposed "é" are one account. Lengths are checked on the normalised value.

Tables (migrations `202611191227_auth.py`, `202611192012_auth-roles.py`):
- `account`: `id` bigint identity; `email` varchar(254) unique (`uq_account_email`), checked lower-case and 3..254; `display_name` varchar(80), checked not blank; `password_hash` (argon2id PHC string); `created_at`.
- `account_session`: `token_hash` char(64) PK (SHA-256 hex of the cookie token); `account_id` FK `account.id` ON DELETE CASCADE, indexed; `created_at`, `expires_at` (checked after `created_at`).
- `account_role`: PK `(account_id, role)`; `account_id` FK `account.id` ON DELETE CASCADE; `role` varchar(16) checked `IN ('trainer', 'admin')`, indexed; `granted_at`.

Roles (ADR 0006): every account is a student (never stored); `trainer` and `admin` are rows of `account_role` (`schemas.Role`); path owner is derived from owning a path. Panels (`service.panels_for`, design note `s_panels`): `student` always, `admin` with the `admin` role, `owner` when the account owns a path (`roadmaps.ownership`). Roles load in the same query as the session lookup (`joinedload`).

Access policies (`policies.py`, registered with `@access_policy`, so a route using one passes the deny-by-default startup check):
- `require_student`: any signed-in account; returns `CurrentAccount` (`id`, `display_name`, `roles: frozenset[Role]`); visitor or expired session → 401 `not_signed_in` "Sign in to continue.".
- `require_admin`: signed out → 401 `not_signed_in`; without `admin` → 403 `forbidden` "You do not have access to this.".
- A route that needs the account takes `account: CurrentAccountDep`; one that only gates uses `dependencies=[Depends(require_admin)]` on the route or its router. Ownership (a path's owner) is not a policy yet; IDs from the URL are never trusted for it.

Demo accounts (`seed.py`, dev and test only; production seeds none), upserted on email: نور سليمان `nour@tadrij.example` (student), ليلى حدّاد `layla@tadrij.example` (trainer), منى العمري `muna@tadrij.example` (admin). Password `DEMO_ACCOUNT_PASSWORD`, hashed only when the account is created (an existing account keeps its hash); roles granted idempotently.

First admin: `cd backend && .venv/bin/python -m app.auth.create_admin --email <e> --name <n> [--existing]` (with `DATABASE_URL` set). For a new email it reads the password twice without echo (two stdin lines when not a terminal), applies the sign-up rules and creates the account with `admin`. An email that already has an account is refused unless `--existing` is passed; then it asks that account's current password once (no echo) and grants `admin` only when it matches (password and name unchanged), because sign-up is public and unverified. Prints `Account <id> (new account|existing account) is an admin.`. Exit 1 with `Refused: <field>: <reason>` on stderr for an invalid email, name or password, a missing or mismatched repeat, a wrong current password or a missing argument; never prints the password; logs `auth.admin_granted account_id=<id> account=new|existing` as a JSON line on stdout.

Cookie `tadrij_session`: 32 random url-safe bytes, `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` outside development, `Max-Age` 30 days. The session lives 30 days from creation on the app clock (not sliding); at `expires_at` it is expired.

Rules:
- One email is one account however it is typed (stored normalised as above). A taken email gives 409, also for two racing sign-ups (`ON CONFLICT DO NOTHING`).
- Passwords are stored only as argon2id hashes (`argon2-cffi` defaults, RFC 9106).
- The token is never stored; signing up or in ends the session the browser's cookie named and issues a new one. Signing in also deletes the account's expired sessions and replaces a hash made with weaker argon2 parameters than today's defaults.
- Generic auth errors (roadmap Decisions): an unknown email and a wrong password get the same 401 body, and an unknown email still runs one argon2 verify against a per-process dummy hash, so timing does not tell them apart.
- Login throttling (roadmap Decisions): per client address (bucket `sign-in`, counted before validation) and per normalised email (bucket `sign-in-email`, HMAC-keyed, counted before the password check, successes included), so guessing one account's password from many addresses is limited too.
- A missing, malformed (not url-safe or over 128 chars), unknown or expired cookie reads as a visitor; the lookup is one query.
- Every account has the `student` panel, admins also `admin` (design note `s_panels`, ADR 0006).
- Responses carry only `viewer` (no id, email, hash or token). Any response that sets a cookie is `Cache-Control: no-store` (core security headers).
- Logs: `auth.sign_up outcome=created account_id=<id>` or `outcome=exists`; `auth.sign_in outcome=succeeded account_id=<id>` / `failed` / `throttled`; `auth.sign_out`; never an email, name, password or token.

Module interface: `passwords.hash_password(plain)`, `passwords.verify_password(hash, plain)`, `passwords.needs_rehash(hash)`, `passwords.dummy_hash()`; `sessions.start(db, account_id, request, response, settings)`, `sessions.account_for(db, request)`, `sessions.end(db, request, response)`, `sessions.end_expired(db, account_id)`; `service.sign_up(db, form, request, response, settings) -> Viewer`, `service.sign_in(db, form, request, response, settings) -> Viewer`, `service.sign_out(db, request, response)`, `service.limit_sign_in_by_address(request, settings)`, `service.viewer_for(request, db) -> Viewer | None`, `service.panels_for(account, owns_path)`, `service.account_with_email(db, email)`, `service.create_account(db, form)`, `service.grant_role(db, account_id, role)`; `policies.require_student`, `policies.require_admin`, `policies.CurrentAccountDep`; `seed.seed_demo_accounts(session, settings)`; `create_admin.main(argv, bind=None)`.

Files: `models.py`, `passwords.py`, `sessions.py`, `account_limit.py` (app-wide limit on a signed-in account's writes, `RATE_LIMIT_ACCOUNT_WRITES_PER_MINUTE`, SEC-05), `schemas.py` (`Role`, `SignUpForm`, `SignInForm`, `normalise_email`), `service.py`, `policies.py`, `router.py`, `seed.py`, `create_admin.py`. Tests: `tests/test_auth_sign_up.py`, `tests/test_auth_sign_in.py`, `tests/test_auth_roles.py`.

## Email confirmation, password reset and Google sign-in (item 26 `account-email`, ADR 0016)

| Endpoint | Access | Response |
|---|---|---|
| `POST /api/auth/verify-email {token}` | public, CSRF, `verify-email` per address | 204 (again is fine); 400 `invalid_token`. |
| `POST /api/auth/resend-verification` | signed in, CSRF, one a minute per account | 204 (also when already verified, no mail); 401; 429; 503 `mail_unavailable`. |
| `POST /api/auth/forgot-password {email}` | public, CSRF, per address and 3 a minute per email | always 202 `{"status": "accepted"}`; 422 for a malformed address; 429. |
| `POST /api/auth/reset-password {token, password}` | public, CSRF, `reset-password` per address | 204, all sessions of the account end, the email counts as verified; 400 `invalid_token`; 422 `fields.password` as in sign-up. |
| `GET /api/auth/google/start?next=` | public, 404 when off | 302 to Google plus the `tadrij_google_state` cookie (HttpOnly, SameSite=Lax, 10 minutes, path `/api/auth/google`). |
| `GET /api/auth/google/callback?code&state` | public, 404 when off | 302 to `next`, else `/onboarding` (new account) or `/dashboard`, with a new session; any failure 302 to `/sign-in?error=google`. |

The viewer gains `email_verified`; `GET /api/site` gains `google_sign_in`. Tables: `account.email_verified_at` (nullable), `account_identity` (`provider`, `subject` unique, `account_id` FK cascade) in `202612041200_account-email.py`. Files: `email_tokens.py` (signed tokens), `account_mail.py` (bilingual mails), `email_service.py`, `google.py` (the only module that speaks to Google; `fetch_identity` is the test seam), `google_service.py` (state cookie, linking rules). Settings: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` (both or neither). Tests: `tests/test_account_email.py`, `tests/test_google_sign_in.py`.

