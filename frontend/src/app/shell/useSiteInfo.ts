/** What the public may know about the deployment (`GET /api/site`), for the footer. */
import { type SiteInfo, useSiteQuery } from "../../features/seo/useBrand";

export type { SiteInfo };

/** The site info, or `null` while loading or when the call failed (the footer omits the email). */
export function useSiteInfo(): SiteInfo | null {
  return useSiteQuery().data ?? null;
}
