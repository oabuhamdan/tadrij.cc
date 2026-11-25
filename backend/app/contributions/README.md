# contributions

Resources the community suggests for a topic level (P13, S06, the "From the community" block of the topic panel). This folder holds the read side and the "useful" votes; submitting, "my contributions", resending and the path overview come with the later features of the item. Reviewing is item 17, hiding by an admin item 20.

## Endpoints
- `GET /api/paths/{slug}/contributions?topic=<slug>&depth=1..3&limit&offset` (public): accepted, not hidden contributions of a live path, newest decision first (`decided_at desc, id desc`); default limit 12, max 50. `CommunityPage`: `items [{id, kind, title, url, note, depth, topic {slug, title}, author_name, decided_at, useful_count, voted, mine, cover_kind}]`, `total`, `limit`, `offset`, `owner_name`. A signed-in viewer gets `voted` and `mine`; a visitor false. An unknown `topic` is an empty page. 404 `path_not_found` for a malformed, unknown, draft or coming-soon path; 422 for `topic` or `depth` out of range.
- `PUT` / `DELETE /api/contributions/{id}/useful` (signed in): set or clear my vote; idempotent; returns `{useful_count, voted}`. 401 `not_signed_in`, 403 `forbidden` on your own contribution, 404 `contribution_not_found` for an unknown, hidden or not accepted one, or one whose path is not live.

## Tables
- `contributions`: account, topic, `depth` 1..3, `kind` (article, video, exercise, book, cheatsheet), `title`, `url`, `reason`, `status` (in_review, accepted, changes_requested, duplicate, snoozed, declined), `reviewer_note`, `reviewed_by_account_id`, `submitted_at`, `decided_at`, `resubmitted_at`, `hidden_at`, `useful_count`. Checks keep lengths, a note on a refusal or change request and a date on a decision; a unique partial index allows one open row per topic, depth and link (a declined or duplicate link may be sent again).
- `contribution_votes`: primary key `(contribution, account)`, so one vote per account.

## Rules
- Public rows are `status = 'accepted'` and `hidden_at IS NULL` on a `live` path. The author is shown by `display_name` only; no email, account id, `reason`, reviewer or `hidden_at` is ever returned.
- A stored link is re-validated on read (`validate_user_url`); a row whose link fails is dropped and logged by id.
- `useful_count` moves by one in the same transaction only when a vote row was really inserted or deleted. Seeded rows start with the design's sample counts without vote rows.
- A row whose stored link fails is dropped after paging, so a page can hold fewer than `limit` items and `total` can exceed the items ever returned: the frontend "Show more" must stop on an empty page, not only when `offset + items >= total`.
- Fixed number of queries for any number of rows: path, count, page, and one for the viewer's votes.

## Seed
Demo authors `ahmad@`, `hiba@`, `sameer@`, `rana@` `masar.example` (password from the demo setting) and the ten sample rows of `web-development` (six on P13 plus Nour's four on S06, plus none in production). Rows are inserted only when missing, so decision dates stay offsets from the first seed. Each uses a depth its topic has (git has one level, react two).
