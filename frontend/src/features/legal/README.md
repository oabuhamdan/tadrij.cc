# legal (frontend)

The Privacy Policy and the Terms of Use (roadmap item 23, feature `legal`; ADR 0011, ADR 0013). No endpoint of its own, no tables.

- Routes: `/privacy` and `/terms` (public, `SiteLayout` with a back bar to Home). The footer's second link group shows both (`LEGAL_PATHS` in `app/shell/sitePaths.ts`); the analytics banner links to `/privacy`. The server's title and description for both are in `backend/app/seo/routes.py`.
- Data: `GET /api/site` through `useSiteQuery`: `brand` fills `{{brand}}`, `contact_email` fills the `<mail>` links, `legal_reviewed` hides the draft notice. Nothing about the operator is typed in the code or the copy.
- Rule: `DraftNotice` tops both pages unless `legal_reviewed` is true (`useIsDraft` fails safe: loading or failed counts as draft); while draft, the description meta starts with "Draft:". The operator sets `LEGAL_REVIEWED=true` after a lawyer has reviewed the texts.
- Components: `PrivacyPage` and `TermsPage` (thin) over `LegalPage`; `LegalSection` renders one section from `strings.{en,ar}.json` (namespace `legal`: `<doc>.<section>.title|body[]|list[]|after[]`; `sections.ts` lists the order). One `h1`, one `h2` per section.
- The text describes what the product does today (account and learning data, contributions shown with the display name, opt-in progress card, Contact Us email, Google Analytics only after consent, the two strictly necessary cookies, logs without personal data, deletion by email). It is a draft: when the product collects something new, change the copy in both languages.
- Journeys: `frontend/e2e/legal.spec.ts` (the reviewed state is stubbed through `/api/site`); the sweep table lists both routes.
