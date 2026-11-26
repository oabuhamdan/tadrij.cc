# contributions

Resources the community suggests for a topic level (P13, S06, the "From the community" block of the topic panel). This folder holds the read side, the "useful" votes and submitting; "my contributions", resending and the path overview come with the later features of the item. Reviewing is item 17, hiding by an admin item 20.

## Endpoints
- `GET /api/paths/{slug}/contributions?topic=<slug>&depth=1..3&limit&offset` (public): accepted, not hidden contributions of a live path, newest decision first (`decided_at desc, id desc`); default limit 12, max 50. `CommunityPage`: `items [{id, kind, title, url, note, depth, topic {slug, title}, author_name, decided_at, useful_count, voted, mine, cover_kind}]`, `total`, `limit`, `offset`, `owner_name`. A signed-in viewer gets `voted` and `mine`; a visitor false. An unknown `topic` is an empty page. 404 `path_not_found` for a malformed, unknown, draft or coming-soon path; 422 for `topic` or `depth` out of range.
- `PUT` / `DELETE /api/contributions/{id}/useful` (signed in): set or clear my vote; idempotent; returns `{useful_count, voted}`. 401 `not_signed_in`, 403 `forbidden` on your own contribution, 404 `contribution_not_found` for an unknown, hidden or not accepted one, or one whose path is not live.
- `POST /api/paths/{slug}/topics/{topic_slug}/contributions` (signed in, CSRF): send `{kind, depth, title, url, reason}`; 201 `MyContribution` (`status in_review`). 422 `validation_error` with `fields` (`invalid_url` for the link), 422 `level_not_available`, 404 `path_not_found` / `topic_not_found` (also draft, fork, milestone, malformed slug), 409 `duplicate_contribution` (`fields.url`), 409 `too_many_open`, 429 `rate_limited`.
- `GET /api/contributions/targets` (signed in): live paths with their `topic` stops and `available_levels`, for the form selects.

## Tables
- `contributions`: account, topic, `depth` 1..3, `kind` (article, video, exercise, book, cheatsheet), `title`, `url`, `reason`, `status` (in_review, accepted, changes_requested, duplicate, snoozed, declined), `reviewer_note`, `reviewed_by_account_id`, `submitted_at`, `decided_at`, `resubmitted_at`, `hidden_at`, `useful_count`. Checks keep lengths, a note on a refusal or change request and a date on a decision; a unique partial index allows one open row per topic, depth and link (a declined or duplicate link may be sent again).
- `contribution_votes`: primary key `(contribution, account)`, so one vote per account.

## Rules
- Public rows are `status = 'accepted'` and `hidden_at IS NULL` on a `live` path. The author is shown by `display_name` only; no email, account id, `reason`, reviewer or `hidden_at` is ever returned.
- A stored link is re-validated on read (`validate_user_url`); a row whose link fails is dropped and logged by id.
- `useful_count` moves by one in the same transaction only when a vote row was really inserted or deleted. Seeded rows start with the design's sample counts without vote rows.
- A row whose stored link fails is dropped after paging, so a page can hold fewer than `limit` items and `total` can exceed the items ever returned: the frontend "Show more" must stop on an empty page, not only when `offset + items >= total`.
- Fixed number of queries for any number of rows: path, count, page, and one for the viewer's votes.
- Sending: `kind` is article, video, exercise or book (`cheatsheet` is refused from the form); `title` 3 to 160 and `reason` 5 to 300 characters after trim, NFC-normalised; the title collapses whitespace runs. Control characters (a line feed is kept in `reason`), line or paragraph separators and bidi override/isolate characters are refused, as is text with nothing visible. Text is stored as plain text. The link goes through `HttpsUrl` (https only, no user-info or IP literal, at most 2048, stored with a lower-case host); no host allowlist. Bodies with extra fields are refused.
- Limits: IP bucket `contribute` 20 a minute and per-account bucket `contribute-account` 5 a minute (failed requests count; 429 with `Retry-After`). At most 20 contributions per account in `in_review`, `changes_requested` or `snoozed`, counted after locking the account row so parallel sends cannot exceed it. One open link per topic level, enforced by the unique partial index `uq_contributions_open_url` (a declined or duplicate link may be sent again).
- The author is always the session's account; the text of a suggestion is never logged.

## Seed
Demo authors `ahmad@`, `hiba@`, `sameer@`, `rana@` `masar.example` (password from the demo setting) and the ten sample rows of `web-development` (six on P13 plus Nour's four on S06, plus none in production). Rows are inserted only when missing, so decision dates stay offsets from the first seed. Each uses a depth its topic has (git has one level, react two).
