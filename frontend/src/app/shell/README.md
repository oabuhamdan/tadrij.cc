# shell

The frame every public page is drawn in (spec feature 3, `site-shell`; design `SiteHeader`, `SiteFooter`, `M01-MobileMenu`, canvas version 1794946293-bec5). Owned by item 2; later items consume it through `index.ts`.

## Use it in a page

```tsx
usePageTitle(t("roadmaps:title"));           // "Roadmaps · Masar"; no argument on Home
<SiteLayout active="roadmaps" back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("roadmaps:title")}>
  …page content…
</SiteLayout>
```

- `SiteLayout({active?, back?, crumb?, children})`: skip link, navbar, the back bar when `back` is given (every page except Home), `<main id="main">`, footer.
- `active` is one of the six sections and is underlined with `aria-current="page"`.

## Pieces

- `SiteHeader`: logo, the six sections, language button, account area. Visitor: Sign in, Sign up. Signed in (student mode): My panel and `AccountMenu`. While the viewer loads the account area is a blank box of fixed width. Under 900px only the logo and `PhoneMenu` show.
- `AccountMenu`: avatar button (`aria-haspopup="menu"`) and a `role="menu"` listing only the viewer's panels. Arrow keys, Home and End move; Escape closes and gives focus back to the button; a click outside or Tab closes it.
- `BackBar`: Back link (chevron mirrored by direction) and the breadcrumb `nav`.
- `SiteFooter`: tagline, the "Learn" and "Masar" link groups (Sign in for a visitor, My panel when signed in), the contact email from `GET /api/site` (left out while loading or on error), language button, "© year" from the app clock.
- `PhoneMenu` (M01): "Menu" button and a full-screen `Modal` (focus trap, Escape, focus return) with the logo, Sign up and Sign in or the viewer's card (name, panel count, a link per panel), the six sections and the language button. Any link closes it.
- `LanguageButton`: shows the other language's name and is labelled in that language.

## Site paths

`sitePaths.ts` names every address the shell links to: `/`, the sections (`/roadmaps`, `/courses`, `/live`, `/calendar`, `/trainers`, `/contact`), `/sign-in` and `/sign-up` (item 3), and each panel's items (`/dashboard`, `/my/…`; `/owner`, `/owner/…`; `/admin`, `/admin/…`). The feature that serves a page serves exactly that path; until it lands the link shows not found.

## Viewer

`useViewer()` reads `GET /api/viewer` (query key `VIEWER_QUERY_KEY`, 60 s stale) and returns `{status: "loading" | "ready", viewer: {display_name, panels} | null}`. A failed call counts as a visitor, so the navbar never shows an error. The panels come in the order student, owner, admin.

Item 3 (`auth`) plugs in by filling `current_viewer` on the backend, invalidating `VIEWER_QUERY_KEY` after sign-in and sign-out, and adding Sign out to `AccountMenu` and `PhoneMenu`. The menus are a presentation of the viewer only; every panel endpoint still checks access on the server.

## Rules

- design note `n_comp`: the back bar is on every screen except Home.
- design note `s_panels`: the avatar menu and the phone card list only the panels the viewer has.
- The SiteHeader logo is used everywhere, the phone menu included (M01 draws another; spec decision).
- Journeys: `frontend/e2e/site-shell.spec.ts`, `frontend/e2e/shell.spec.ts`.
