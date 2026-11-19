# contact

Contact Us page (design P11, roadmap item 18): a form whose message the server emails to the team (`CONTACT_EMAIL`); nothing is stored. Backend: `backend/app/contact/`.

- Route: `/contact` (`SiteLayout`, navbar item "Contact Us" current). `?subject=course_question|become_trainer|technical|suggestion` preselects the subject; other values are ignored.
- Endpoint: `POST /api/contact` through `src/api/client.ts` (`useSendContactMessage`); the team address in "Other ways" comes from `GET /api/site` (`useSiteInfo`, omitted while loading or on error). No tables.
- Rules: `validateContactMessage` mirrors the server limits (name 1..80, email 3..254 with a dotted domain, message 10..4000 after trimming); the first wrong field takes focus and nothing is sent. A 422 shows the same field messages. A 429 shows "Too many messages", a 503 or any other failure the "not sent" alert; typed text is always kept. While sending the button is `aria-disabled` and a second submit is ignored. The name is prefilled from a signed-in viewer until the person edits it. After a send, focus moves to the confirmation heading; "Send another message" gives an empty form and focuses the name.
- Components: `ContactPage`, `ContactForm`, `ContactSent`, `OtherWays`, `ContactFaq`. Copy in `strings.{en,ar}.json` (namespace `contact`).
- Journeys: `frontend/e2e/contact.spec.ts`; Vitest: `validateContactMessage.test.ts`.
