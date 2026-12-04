# seo (frontend)

Language in the address, page meta and the brand (roadmap item 23, feature `public-html`; ADR 0011).
The API composes the HTML of public pages (`backend/app/seo/README.md`); this folder keeps the app
in step with it.

## Language in the URL
- Arabic keeps the existing addresses; English is under `/en`. `languagePrefix.ts`:
  `languageOfPath`, `basenameFor` (the router basename, `/en` or `/`), `twinPath` (the same page in
  the other language, search and hash kept). `/english` and `/enroll` are not prefixes.
- `public/boot.js` reads the prefix, sets `<html lang dir>` and sends a visitor whose stored
  language (`tadrij.lang`) is `en` and who opened an unprefixed address to its `/en` twin before the
  app starts. The URL wins afterwards; the stored value is only that default.
- `i18n/language.ts` `initialLanguage()` is the prefix; `app/router.tsx` uses it as `basename`, so
  no link or navigation in any feature changed. `LanguageButton` stores the choice and loads the twin
  address (full page load); its accessible name is unchanged.

## Page meta
`usePageMeta` (called by `usePageTitle`, `HomePage`) updates `<title>`, the description, canonical,
the `hreflang` alternates and `robots` after client-side navigation. It edits the elements the
server wrote, found by `data-seo`, and creates one only when missing, so the head never holds two
canonicals (`pageMetaDom.ts`). Origins come from `GET /api/site` `public_base_url`, never from the
browser. Panel and account routes (`privateRoutes.ts`, the robots.txt list) and the not-found page
are `noindex` and carry no canonical. A page that passes no description keeps the one in the head.

## Brand
`useBrand()` reads the name, tagline and mark from `GET /api/site` (shared query key `["site"]`),
with `…` while loading or after a failure. `BrandSync` (mounted in `App`) feeds the name to every
string's `{{brand}}`. `brandLiteral.test.ts` fails when the English brand literal (or the Arabic brand phrases) is
spelled in `src/` outside the generated API types. The header logo and footer show the API's name;
the drawn logo tile is the design's and stays (the mark character is used by the favicon, manifest
and previews).

## Shared files changed (additive)
`i18n/language.ts` (`initialLanguage` replaces `readStoredLanguage`), `i18n/i18n.ts` (language from
the address, `{{brand}}` default, `setBrandName`), `i18n/useLanguage.ts` (no `setLanguage`),
`public/boot.js`, `index.html`, `app/router.tsx`, `app/App.tsx` (`BrandSync`),
`app/shell/{LanguageButton,Logo,SiteFooter,usePageTitle,useSiteInfo}`, `app/NotFoundPage.tsx`,
`app/HomePlaceholder.tsx`, and the brand strings in the string files of `app`, `landing`, `contact`
and `admin-users`.
