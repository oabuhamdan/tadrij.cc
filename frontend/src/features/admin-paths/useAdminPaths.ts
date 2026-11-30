/** The admin path list (`GET /api/admin/paths`), 20 at a time in display order. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AdminPath = components["schemas"]["AdminPathRow"];
export type PathOwner = components["schemas"]["AdminPathTrainerOption"];
export type PathStatus = AdminPath["status"];

export const PATHS_KEY = ["admin-paths"] as const;
const PAGE_SIZE = 20;

/** Pages of paths; `enabled` waits for the viewer to be an admin. */
export function useAdminPaths(enabled: boolean) {
  return useInfiniteQuery({
    queryKey: PATHS_KEY,
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) => ok(api.GET("/api/admin/paths", { params: { query: { limit: PAGE_SIZE, offset: pageParam } } })),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
