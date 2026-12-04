/** The two UI languages, their direction, and the stored choice (`localStorage['tadrij.lang']`). */

import { languageOfPath } from "../features/seo/languagePrefix";

export const LANGUAGES = ["ar", "en"] as const;
export type Language = (typeof LANGUAGES)[number];
export type Direction = "rtl" | "ltr";

/** Arabic first (roadmap Decision): a first visit opens in Arabic, right to left. */
export const DEFAULT_LANGUAGE: Language = "ar";
/** Read by `public/boot.js` too, before the app loads; keep the two in step. */
export const STORAGE_KEY = "tadrij.lang";

export function isLanguage(value: unknown): value is Language {
  return value === "ar" || value === "en";
}

export function directionOf(lang: Language): Direction {
  return lang === "ar" ? "rtl" : "ltr";
}

/** The language of the address (`/en` prefix is English), which `public/boot.js` also applied. */
export function initialLanguage(): Language {
  return languageOfPath(window.location.pathname);
}

/** Remembers the last explicit choice (the default for a later unprefixed visit); blocked storage forgets it. */
export function storeLanguage(lang: Language): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, lang);
  } catch {
    // storage blocked (private window, policy): the choice lasts for this page only
  }
}

/** Applies the language to `<html lang dir>`, as `boot.js` does before the first render. */
export function applyToDocument(lang: Language): void {
  document.documentElement.lang = lang;
  document.documentElement.dir = directionOf(lang);
}
