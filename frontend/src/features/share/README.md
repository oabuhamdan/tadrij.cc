# share (frontend)

Share action and owner share kit (roadmap item 23, feature `share-previews`; backend in
`backend/app/seo/README.md`). No route of its own; no third-party script, SDK or iframe: every channel is a plain link.

## Components
- `ShareMenu` / `PageShareMenu`: a "Share" button opening a `role="menu"` popover (aligned to the logical start, shifted to stay inside the viewport margins): Share... (only where `navigator.share` exists), Copy link, WhatsApp, X, LinkedIn. Arrow keys, Home and End move; Escape closes and returns focus; Tab or an outside click closes. Copy link says "Copied" in a polite status; when the clipboard is blocked the tagged address appears in a selected read-only field. Links use `target="_blank" rel="noopener noreferrer"`. `PageShareMenu` shares the page being viewed and renders nothing until `GET /api/site` gave the public origin.
- `ShareKit`: owner overview card for the selected path. Live: per language (Arabic, English) the tagged public link with copy, the preview image (`/api/seo/og/path/<slug>.png?lang=`, same origin, alt text, `Download image`) and a suggested post with copy, plus the menu. Draft or coming soon: an explanation instead. A failing image keeps links and post text.
- `shareUrls.ts` (pure, Vitest): `canonicalShareAddress(publicBaseUrl, pathname, lang)`, `taggedAddress` (`utm_source=<channel>&utm_medium=share`), `shareLink` per channel. The origin is always `public_base_url`, never `window.location`.

## Mounted in (additive, one component each)
`roadmap-map/PathHeader` (path map header), `trainers/TrainerHeader` (profile header), `owner-overview/OverviewPage` (the kit under the header).

## Strings
Namespace `share` (`strings.en.json`, `strings.ar.json`). The post template is rendered in each block's own language (`t(..., {lng})`).
