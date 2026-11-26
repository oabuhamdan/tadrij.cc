/** The three latest accepted contributions for Home (`GET /api/contributions/recent`); a failure shows nothing and never blocks the page. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type RecentContributionData = components["schemas"]["RecentContribution"];

/** design: P01 lists three. */
export const RECENT_LIMIT = 3;

export function useRecentContributions() {
  return useQuery({
    queryKey: ["landing", "recent-contributions"],
    queryFn: () => ok(api.GET("/api/contributions/recent", { params: { query: { limit: RECENT_LIMIT } } })),
    retry: false,
  });
}
