/** Whether the legal texts are still a draft: true until `GET /api/site` says they were reviewed. */
import { useSiteQuery } from "../seo/useBrand";

/** Fails safe: while the answer is loading or failed, the pages count as a draft. */
export function useIsDraft(): boolean {
  return useSiteQuery().data?.legal_reviewed !== true;
}
