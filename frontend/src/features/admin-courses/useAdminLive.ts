/** The admin live schedule (`GET /api/admin/live`), 20 at a time: upcoming first, then ended. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AdminLive = components["schemas"]["AdminLiveRow"];

const PAGE_SIZE = 20;

/** Pages of live sessions; only fetched while the Live sessions tab is open. */
export function useAdminLive(enabled: boolean) {
  return useInfiniteQuery({
    queryKey: ["admin-live"],
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(api.GET("/api/admin/live", { params: { query: { when: "all", limit: PAGE_SIZE, offset: pageParam } } })),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
