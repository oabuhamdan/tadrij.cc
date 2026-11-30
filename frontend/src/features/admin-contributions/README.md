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
