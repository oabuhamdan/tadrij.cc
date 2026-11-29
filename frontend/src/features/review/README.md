# review (frontend)

The path owner's queue of learners' suggestions (design O06). Backend in `backend/app/review/`; this folder has the queue and detail (feature `review-queue`) and the decisions (feature `review-decide`).

## Review queue

- Route `/owner/contributions` (`routes.tsx`, lazy `ReviewPage`) in the owner panel through `OwnerPanelPage` (side item `contrib`, back to `/owner`, crumb; visitor and student get the shell's panel guard; `?path=` picker only with several owned paths). The waiting count is the side menu's badge (`badges` prop of `OwnerPanelPage`).
- Data: `GET /api/owner/paths/{slug}/review?tab&limit&offset` (`useReviewQueue`, 20 a page, "Show more"). The waiting tab is always loaded (it feeds the detail, the keys, the counts and the header); the chosen tab is a second query when it is not waiting.
- `ReviewHeader`: ring and "N left of M" from `decided_today` and `counts.waiting`, "You finished all" when nothing waits, the average line only when `review_days` is not null.
- `QueueTabs` (`?tab=`, counts, arrow keys), `QueuePanel` (loading, error with retry, "Nothing here", "Show more"), `QueueRow` (tag from `rowTag.ts`: age through `relativeAge`, or the status). Only waiting rows open; `?open=<id>` names the open one (default the first, `selection.ts`).
- `ReviewDetail`: author history and trust chip, topic and level, title, kind chip, the link as text plus "Open the link" (`safeHttpsUrl`, `target=_blank`, `rel="noopener noreferrer nofollow ugc"`), the author's reason, `ChecksGrid` (failed check in the warning style) and `DuplicateWarning`. All user text is rendered as text with `dir="auto"`.
- `AllDone` when nothing waits: links to `/roadmaps/<slug>/contributions` and `/owner`.
- `J` and `K` move the open row (`useSelectionKeys`, ignored in fields and with modifiers).
- Strings: namespace `review` (EN and AR). Journeys: `frontend/e2e/review.spec.ts`; Vitest: `selection.test.ts`, `rowTag.test.ts`.

## Review decide

- `DecisionPanel` (in `ReviewDetail`): note field (500 counter, hint that an accepted note is public, `aria-invalid` and a required message), three quick-note chips that fill it, buttons Accept `1`, Ask for changes `2`, Duplicate `3`, Later `H` (each with `aria-keyshortcuts`) and Decline; all disabled while a write is sending.
- `useDecisionFlow` owns the note, the required-note rule (changes and decline), the write (`useDecide`, `useUndo` in `useReviewWrites.ts`: `POST .../review/{id}/decision` and `.../undo`), opening the next waiting row, the toast (`role="status"`, names the author on accept, Undo for 6 s, `UNDO_TOAST_MS`) and the "Already handled" alert on a 409. Every write refetches all tabs of the queue, so counts, ring and menu badge follow.
- Keys: `shortcuts.ts` (`shortcutFor`, pure, Vitest) and `useReviewShortcuts`; `1 2 3 H` answer, `Z` undoes while the toast offers it; ignored in fields and with a modifier. `2` with an empty note focuses the note and shows the required message.
- Journeys: `frontend/e2e/review-decide.spec.ts` decides only rows it sends itself: English works Sara's `data-analysis` queue (and finishes it), Arabic Layla's `web-development` queue by unique titles.
