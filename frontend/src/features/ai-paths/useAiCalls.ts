/** The audit list of model calls (`GET /api/admin/ai-paths/calls`), newest first, 20 at a time (roadmap item 28, feature ai-audit). */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AiCall = components["schemas"]["CallRow"];
export type AiCallOutcome = AiCall["outcome"];
export type AiCallTool = AiCall["tool"];

const PAGE_SIZE = 20;

/** Pages of calls; `enabled` waits for the viewer to be an admin. */
export function useAiCalls(enabled: boolean) {
  return useInfiniteQuery({
    queryKey: ["admin-ai-paths-calls"],
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) => ok(api.GET("/api/admin/ai-paths/calls", { params: { query: { limit: PAGE_SIZE, offset: pageParam } } })),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
