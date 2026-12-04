# contact

Contact Us: a visitor's **contact message** is emailed to the team (`CONTACT_EMAIL`) and the team replies by email. Tadrij keeps no copy: no table, migration or seed (roadmap Decision "no in-platform inbox").

| Endpoint | Access | Response |
|---|---|---|
| `POST /api/contact` | public, CSRF, 5 per client per minute (`rate_limit("contact")`) | 200 `{"status": "sent"}` |

Body: `name` 1..80 (no control characters, no U+2028/U+2029 separators, no `=?`), `email` 3..254 (one `@`, dot-atom local part 1..64 with no `<`, `>`, `,` or quotes, domain of two or more labels of at most 63 characters; an internationalised domain is converted to punycode, which is what the team receives), `subject` (`course_question`, `become_trainer`, `technical`, `suggestion`), `message` 10..4000 (CRLF becomes LF; controls other than LF and tab refused), `language` (`ar` default, `en`). Strings are stripped first; unknown fields are refused.

Errors (envelope `{code, message, fields}`): 403 `csrf_failed`, 413 `payload_too_large`, 422 `validation_error` (`fields.<name>`: `missing`, `too_short`, `too_long`, `invalid_choice`, `invalid_format`), 429 `rate_limited` with `Retry-After`, 503 `mail_unavailable`. `GET /api/contact` is 405.

What the team receives (`service.compose`): `To` = `CONTACT_EMAIL`; `From` = "Tadrij contact form" `<MAIL_FROM>`; `Reply-To` = the sender; `Subject` = `[Tadrij] <English subject label> from <name>`; `Date` and "Sent at" from the app clock; plain UTF-8 body with name, email, subject, language, time and text. The strict SMTP policy refuses a CR or LF in any header.

Mail interface (`mailer.py`, `MAIL_BACKEND`): `smtp` (stdlib, verified TLS, STARTTLS required for `starttls`, login only with `SMTP_USERNAME`, `SMTP_TIMEOUT_SECONDS`), `outbox` (one `.eml` per message in `MAIL_OUTBOX_DIR`, dev), `memory` (records in `sent`, sends nothing; tests and e2e). The mailer is built on first use and kept on `app.state.mailer`. Every delivery failure is `MailUnavailableError`; the only log line has the request id and the exception type, never the message, address or credentials.

Settings: `MAIL_BACKEND`, `MAIL_FROM`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_TIMEOUT_SECONDS` (1..30), `MAIL_OUTBOX_DIR`. Production refuses a non-`smtp` backend, an empty `SMTP_HOST`, `SMTP_SECURITY=none`, a placeholder `MAIL_FROM`, and a username without a password.

Known limit: the stdlib IDNA 2003 codec maps a few characters differently from IDNA 2008 (e.g. `ß` becomes `ss`), so such a domain is converted to the 2003 form.

Files: `router.py` (HTTP only), `service.py`, `schemas.py`, `mailer.py`. Tests: `tests/test_contact.py`.
