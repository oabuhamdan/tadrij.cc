/** The audit list of model calls (`GET /api/admin/ai-paths/calls`), newest first, 20 at a time, optionally filtered (roadmap items 28 and 29, feature ai-audit-actions). */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AiCall = components["schemas"]["CallRow"];
export type AiCallOutcome = AiCall["outcome"];
export type AiCallTool = AiCall["tool"];

/** What the admin narrowed the list to; an absent key means "all". */
export interface AiCallFilters {
  outcome?: AiCallOutcome;
  tool?: AiCallTool;
  token?: number;
}

const PAGE_SIZE = 20;

/** Pages of calls matching `filters` (they stay in every page request); `enabled` waits for the viewer to be an admin. */
export function useAiCalls(enabled: boolean, filters: AiCallFilters = {}) {
  return useInfiniteQuery({
    queryKey: ["admin-ai-paths-calls", filters],
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/admin/ai-paths/calls", {
          params: {
            query: { ...filters, limit: PAGE_SIZE, offset: pageParam },
          },
        }),
      ),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
