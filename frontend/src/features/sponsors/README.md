# sponsors (frontend)

The Sponsors page: a motivating invitation, what a sponsorship pays for, an (empty for now) list of sponsors and how to write to us. No endpoint of its own, no tables.

- `SponsorBand` (Home page, after the open paths) and an amber "Sponsor us" pill in the header and phone menu point here.
- Route: `/sponsors` (public, `SiteLayout` with a back bar to Home). The footer's second link group shows it (`SPONSORS_PATH` in `app/shell/sitePaths.ts`). The server's title and description are in `backend/app/seo/routes.py`; nginx routes the address to the API's page composer like the legal pages.
- Data: `GET /api/site` through `useSiteInfo`: `brand` fills `{{brand}}`, `contact_email` fills the `<mail>` link. The "Write to us" button shows only while the Contact section is visible.
- No sponsor names are stored or typed in the code: when there are sponsors, add the list to this page's copy.
- Journeys: `frontend/e2e/sponsors.spec.ts`.
