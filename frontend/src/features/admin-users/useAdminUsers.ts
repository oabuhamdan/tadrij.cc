/** The directory of accounts (`GET /api/admin/users`), searched and filtered by role, 20 at a time. */
import { keepPreviousData, useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AdminUser = components["schemas"]["AdminUser"];
export type RoleFilter = components["schemas"]["RoleFilter"];
export type RoleCounts = components["schemas"]["RoleCounts"];

export const ROLE_FILTERS: readonly RoleFilter[] = ["all", "student", "trainer", "owner", "admin"];
const PAGE_SIZE = 20;

/** Pages for the search text `q` (blank means everyone) and `role`; the previous list stays while a new one loads. */
export function useAdminUsers(q: string, role: RoleFilter) {
  return useInfiniteQuery({
    queryKey: ["admin-users", q, role],
    initialPageParam: 0,
    placeholderData: keepPreviousData,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/admin/users", {
          params: {
            query: { limit: PAGE_SIZE, offset: pageParam, role, ...(q ? { q } : {}) },
          },
        }),
      ),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
