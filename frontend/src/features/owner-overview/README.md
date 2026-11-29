# owner-overview (frontend)

The path owner's overview (O01), roadmap item 14, feature `path-overview`. Backend in `backend/app/owner_overview/`; the guard, path list and picker come from `features/owner-panel/` (`OwnerPanelPage`).

## Route and address state
- `/owner` (`routes.tsx`, lazy `OverviewPage`) inside `OwnerPanelPage` (active `overview`, back to the site, crumb "Path owner overview").
- `?path=<slug>` (owner panel), `?days=7|30|90` (default 30, written with replace; the old numbers stay on screen, dimmed, while the new period loads) and `?stop=<slug>` (the selected health stop; default the first needing action, else the first to watch, else the first).

## Data
`GET /api/owner/paths/{slug}/overview?days=` through `useOverview` (key `["owner-overview", slug, days]`).

## Parts
- `OverviewHeader`: avatar, "Welcome <first name>", path line (title, status, last review date), `aria-pressed` period buttons.
- `AttentionPanel`: hero line from the sum of the tiles ("N things wait for you today", "Nothing needs you today" at 0, no tiles); one tile per `attention.kind`, linking through `editorLink.ts` (editor at topic and level, students at the risk group).
- `KpiCards`: four cards, counting value (once, not under reduced motion; screen readers hear the final value), change chip by `change_kind` (`changeLabel.ts`), sparkline. No target bars.
- `PathHealth` (trail) and `StopBreakdown`: a button per stop with the shape of its state (`healthShape.ts`: circle good, square watch, diamond bad, dashed no data), the three level bars ("Not available" for an unwritten level), the verdict, the hint sentence chosen by `hintText.ts` from the API's hint code (text lives in the strings files) and "Open in the editor". The trail scrolls inside its box.
- `AtRiskList`: the four idle longest with a profile link to `/owner/students?path=&student=<id>`; "All who stopped (N)" opens the risk group.
- `NextSession`: date, time in the viewer's zone, platform, registered count, topic link check, recording reminder only when `needs_recording`; a note when no session is planned or an ended one has no recording.
- States: loading skeleton, error with retry, no students (hero note, all stops "not enough data").

## Strings
Namespace `owner-overview`, keys under `overview.*` (EN and AR in step). Numbers are Latin digits in both languages. The greeting uses the viewer's display name (Arabic only in the seed).
