/**
 * What a page view may say about an address (ADR 0013): public pages only, the path and the
 * campaign tags, nothing a person typed or owns. Pure, so Vitest covers it.
 */
import { twinPath } from "../seo/languagePrefix";
import { isPrivatePath } from "../seo/privateRoutes";
import type { Language } from "../../i18n/language";

/** Query parameters that reach Google: Google reads the utm tags; `topic` is a public slug. */
const KEPT_PARAMS = ["utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "topic"];
const CARD_PREFIX = "/p/";
const CARD_PATH = "/p";

/** A progress card's address carries a secret token; Google only learns that a card was opened. */
function pathForGoogle(pathname: string): string {
  return pathname.startsWith(CARD_PREFIX) ? CARD_PATH : pathname;
}

/** The kept query as "?a=b", or "" when nothing is kept. */
function keptQuery(search: string): string {
  const source = new URLSearchParams(search);
  const kept = new URLSearchParams();
  for (const name of KEPT_PARAMS) {
    const value = source.get(name);
    if (value !== null && value.length <= 100) kept.set(name, value);
  }
  const text = kept.toString();
  return text === "" ? "" : `?${text}`;
}

/**
 * The address to report for a router location, in the page's language (`/en` for English), or
 * null for panels, sign-in, sign-up, onboarding and invitations, which send no page view.
 */
export function pageViewAddress(pathname: string, search: string, lang: Language): string | null {
  const isCard = pathname.startsWith(CARD_PREFIX);
  if (isPrivatePath(pathname) && !isCard) return null;
  return twinPath(`${pathForGoogle(pathname)}${keptQuery(search)}`, lang);
}
