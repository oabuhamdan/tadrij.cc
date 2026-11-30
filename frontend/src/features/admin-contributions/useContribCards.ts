/** The review-speed cards of every live path (`GET /api/admin/contributions/paths`). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type ContribCard = components["schemas"]["AdminContribPathCard"];
export const CARDS_KEY = ["admin-contrib-cards"] as const;
const MAX_CARDS = 50;

/** One page (at most 50 live paths); `enabled` waits for the viewer to be an admin. */
export function useContribCards(enabled: boolean) {
  return useQuery({
    queryKey: CARDS_KEY,
    enabled,
    queryFn: () => ok(api.GET("/api/admin/contributions/paths", { params: { query: { limit: MAX_CARDS } } })),
  });
}
