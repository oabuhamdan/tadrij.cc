/** The canonical address of the page being viewed, in the viewer's language, or null until the site info is known. */
import { useLocation } from "react-router";
import { useLanguage } from "../../i18n/useLanguage";
import { useSiteQuery } from "../seo/useBrand";
import { canonicalShareAddress } from "./shareUrls";

export function usePageShareAddress(): string | null {
  const { pathname } = useLocation();
  const { lang } = useLanguage();
  const base = useSiteQuery().data?.public_base_url;
  return base ? canonicalShareAddress(base, pathname, lang) : null;
}
