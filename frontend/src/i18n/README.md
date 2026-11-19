# i18n (shared, owned by roadmap items 1 and 2)

Arabic (default, `dir=rtl`) and English (`dir=ltr`) through i18next.

- Strings live in `strings.en.json` and `strings.ar.json` next to the code: `src/app/` (namespace `app`) and each `src/features/<feature>/` (namespace = folder name). They are discovered by `import.meta.glob`; no list to edit. Use `t("<namespace>:<key>")`; nested JSON objects give dotted keys.
- `strings.test.ts` fails when the two languages have different keys, a value is empty, or a plural set is incomplete (Arabic needs `_zero _one _two _few _many _other`, English `_one _other`). ESLint forbids literal text in JSX.
- `useLanguage()` returns `{ lang, dir, setLanguage }`; `setLanguage` switches i18next, `<html lang dir>`, the tab title and remembers the choice in `localStorage['masar.lang']`.
- `public/boot.js` applies the stored language to `<html lang dir>` before the app loads (no flash in the wrong direction). Keep it in step with `language.ts`.
- Shared messages: `app:errors.<code>` for every API error code and `app:fieldErrors.<reason>` for every validation reason (see `src/api/ApiError.ts`).
- Lay out with logical properties (`margin-inline-start`, `inset-inline-end`) so RTL mirrors for free; Stylelint forbids physical ones.
- `useLocalized(text)` (`localized.ts`) picks the current language of a bilingual `{ar, en}` text from the API.
