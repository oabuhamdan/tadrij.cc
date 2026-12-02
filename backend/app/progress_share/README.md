# progress_share

Opt-in public progress card (roadmap item 23, feature `progress-card`; glossary "Progress card").
A learner turns a card on for one path, gets an unguessable link, and can turn it off again;
the old link then stops working at once. Visitors see only a first name, the path and the level.

## Endpoints
| Endpoint | Policy | Answer |
|---|---|---|
| `GET /api/me/paths/{slug}/share` | student | `{enabled, url, reached_depth, percent}`; `url` is `PUBLIC_BASE_URL/p/<token>`. |
| `PUT /api/me/paths/{slug}/share` | student, CSRF | 201 with a new card, 200 with the same token when on; 409 `nothing_to_share` before a completed level. |
| `DELETE /api/me/paths/{slug}/share` | student, CSRF | 204, also with no card and for a path that is no longer live. |
| `GET /api/progress-cards/{token}` | public | `{first_name, path {slug, title}, field {slug, name}, reached_depth, percent}`. Malformed, unknown, revoked or non-live: one 404 `card_not_found`. |

Everything here is `Cache-Control: no-store`. A path that is unknown, draft or coming soon is
404 `path_not_found` on the learner routes. Writes are limited per account by the app-wide
`account-writes` bucket. The account always comes from the session, never from the URL.

Other features read cards through `service.public_card`: `GET /api/seo/og/progress/{token}.png`
(`seo/og_router.py`, `no-store`, 404 for a revoked token) and the page `GET /api/seo/page/p/{token}`
(`seo/page_service.py`: `noindex, nofollow`, never cached, no `ETag`, no structured data, not in
the sitemap, `/p/` disallowed in robots). nginx proxies `/p/<22 characters>` to that page with
`no-store`.

## Table `progress_card`
`id`, `account_id` (cascade), `path_id` (cascade), `token` char(22) unique with a check
`^[A-Za-z0-9_-]{22}$` (16 random bytes from `secrets`, URL-safe base64), `created_at`. Unique
`(account_id, path_id)`. No row means sharing is off; revoking deletes the row.

## Rules (`service.py`)
- `first_name`: the first word of the display name that is not an email, URL, phone or number, at most 40 characters; "Learner" when none or when a word starts with "@". A leading Abd, Abdul, Abdel, Abu (or Arabic equivalent) keeps the next word.
- `reached_depth`: the deepest level whose every counted level is complete (exact, not a rounded
  percent), else null. `percent`: progress at the learner's saved target (Essentials by default).
  Both are computed live on each read, so an undo lowers them.
- A path set back to draft or coming soon hides its cards (404) without deleting the rows.
- Deleting an account deletes its cards.

Files: `models.py`, `schemas.py` (`extra="forbid"`), `service.py`, `router.py`, `wording.py`
(the headline in Arabic and English, shared by the page and the preview). Tests:
`tests/test_progress_card.py`.
