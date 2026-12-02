/**
 * The language in the address (ADR 0011): Arabic keeps the existing addresses, English lives
 * under `/en`. The prefix is the router's basename, so no link in any feature changes.
 */
import type { Language } from "../../i18n/language";

const ENGLISH_PREFIX = "/en";

/** Splits "/a/b?x=1#y" into the path and the rest ("?x=1#y"), so the rest is kept as it is. */
function splitPath(address: string): { path: string; rest: string } {
  const cut = address.search(/[?#]/);
  if (cut === -1) return { path: address, rest: "" };
  return { path: address.slice(0, cut), rest: address.slice(cut) };
}

function hasEnglishPrefix(path: string): boolean {
  return path === ENGLISH_PREFIX || path.startsWith(`${ENGLISH_PREFIX}/`);
}

/** "en" when the path starts with the whole segment `/en` (`/english` and `/enroll` do not). */
export function languageOfPath(pathname: string): Language {
  return hasEnglishPrefix(splitPath(pathname).path) ? "en" : "ar";
}

/** The router basename of a language: `/en` for English, the root for Arabic. */
export function basenameFor(lang: Language): string {
  return lang === "en" ? ENGLISH_PREFIX : "/";
}

/** The same page in `lang`: adds or removes the `/en` prefix, keeping search and hash. */
export function twinPath(address: string, lang: Language): string {
  const { path, rest } = splitPath(address);
  const bare = hasEnglishPrefix(path) ? path.slice(ENGLISH_PREFIX.length) || "/" : path;
  if (lang === "ar") return `${bare}${rest}`;
  return `${bare === "/" ? ENGLISH_PREFIX : `${ENGLISH_PREFIX}${bare}`}${rest}`;
}
