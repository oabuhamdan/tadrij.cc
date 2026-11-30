# admin-contributions (frontend)

Admin screen A05 `/admin/contributions` (roadmap item 20). Backend in `backend/app/admin_contributions/`.

## Reports (feature `reports`)
- Route `admin/contributions` (`routes.tsx`, lazy `AdminContributionsPage`) in the admin `PanelLayout` (`active="contrib"`, back to `/admin`). The request waits for the viewer to be an admin, so a visitor or student sees only the shell's guard.
- Data: `GET /api/admin/reports?state=all&limit=50` (`useAdminReports`, key `["admin-reports"]`); the "N open" tag is the API's `open` count.
- Actions (`useResolveReport`): `POST /api/admin/reports/{id}/hide|keep|reopen`. The answer replaces the row at once, the list is refetched (hiding resolves every report of the same contribution), `admin-overview` is invalidated. Buttons are disabled while pending and carry the contribution title in their label; a toast confirms, a failure toasts the API's message. Hide asks no confirmation: Undo reopens it.
- States: loading skeleton, empty ("No reports"), error with retry.
- Titles, authors and reasons are text (`dir="auto"`); chips carry words, not colour alone.
- Strings: namespace `admin-contributions` (`page.*`, `reports.*`). Journeys: `frontend/e2e/admin-contributions.spec.ts`.
- The "Report" link on community cards lives in `features/contributions` (`ReportLink`).

## Contribution overview (feature `contribution-overview`)
- Path cards (`PathCards`, `PathCard`; `useContribCards`, key `["admin-contrib-cards"]`): `GET /api/admin/contributions/paths?limit=50`. Owner, accepted, waiting, days to review, acceptance bar (grow animation off under reduced motion), and the "waited more than 5 days" line only above zero. `null` values show a dash.
- Table (`ContributionsTable`, `ContribRowView`, `ContribPager`; `useAdminContributions`, key `["admin-contributions", status, page]`): `GET /api/admin/contributions?status=&limit=10&offset=`. Filter pills (role `group`, `aria-pressed`) live in `?status=`, the pager in `?page=`. The table has a 760px minimum width and scrolls inside its own focusable region.
- Restore (`useRestoreContribution`): `POST /api/admin/contributions/{id}/restore` on hidden rows; refetches the table, cards, reports and `admin-overview`, and toasts.
- Each block has its own loading, empty and error state. Strings: `cards.*`, `table.*`. Journeys: `frontend/e2e/admin-contribution-overview.spec.ts` (pager and restore run on intercepted answers, so seeded data is untouched).
