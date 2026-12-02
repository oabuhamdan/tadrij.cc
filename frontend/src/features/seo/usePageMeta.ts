/**
 * Keeps the head in step with the page after client-side navigation (ADR 0011): `<title>`,
 * description, robots and, for an indexable page, canonical and the hreflang alternates built
 * from `PUBLIC_BASE_URL` (the API's `public_base_url`, never the browser's origin).
 */
import { useEffect } from "react";
import { useLocation } from "react-router";
import { useLanguage } from "../../i18n/useLanguage";
import { twinPath } from "./languagePrefix";
import {
  clearAddresses,
  setAddresses,
  setDescription,
  setRobots,
  setTitle,
} from "./pageMetaDom";
import { isPrivatePath } from "./privateRoutes";
import { useSiteQuery } from "./useBrand";

export interface PageMeta {
  /** The full tab title; left alone while undefined (the brand is not known yet). */
  title?: string;
  /** The page summary; left alone while undefined. */
  description?: string;
  /** Forces noindex; panels and account pages are noindex without it. */
  noindex?: boolean;
}

/** The only query parameter that changes what a public page shows (a path's topic). */
function indexableSearch(search: string): string {
  const topic = new URLSearchParams(search).get("topic");
  return topic ? `?${new URLSearchParams({ topic }).toString()}` : "";
}

export function usePageMeta({ title, description, noindex }: PageMeta): void {
  const { pathname, search } = useLocation();
  const base = useSiteQuery().data?.public_base_url;
  const { lang } = useLanguage();
  const hidden = noindex ?? isPrivatePath(pathname);

  useEffect(() => {
    if (title !== undefined) setTitle(title);
  }, [title]);

  useEffect(() => {
    if (description !== undefined) setDescription(description);
  }, [description]);

  useEffect(() => {
    setRobots(hidden);
    if (hidden) {
      clearAddresses();
      return;
    }
    if (!base) return;
    const query = indexableSearch(search);
    const origin = base.replace(/\/+$/, "");
    const arabic = `${origin}${twinPath(pathname, "ar")}${query}`;
    const english = `${origin}${twinPath(pathname, "en")}${query}`;
    const own = lang === "en" ? english : arabic;
    setAddresses({ own, ar: arabic, en: english });
  }, [hidden, base, pathname, search, lang]);
}
