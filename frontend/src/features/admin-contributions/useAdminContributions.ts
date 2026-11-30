/** The all-contributions table (`GET /api/admin/contributions`): one page for a status filter. */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type ContribRow = components["schemas"]["AdminContribRow"];
export type StatusFilter = components["schemas"]["ContribStatusFilter"];

export const STATUS_FILTERS: readonly StatusFilter[] = ["all", "in_review", "accepted", "not_accepted", "hidden"];
export const TABLE_KEY = ["admin-contributions"] as const;
export const PAGE_SIZE = 10;

/** `?status=` as a filter; anything unknown is "all". */
export function statusParam(value: string | null): StatusFilter {
  return STATUS_FILTERS.find((filter) => filter === value) ?? "all";
}

/** One page of rows; the previous page stays on screen while the next loads. */
export function useAdminContributions(status: StatusFilter, page: number, enabled: boolean) {
  return useQuery({
    queryKey: [...TABLE_KEY, status, page],
    enabled,
    placeholderData: keepPreviousData,
    queryFn: () =>
      ok(
        api.GET("/api/admin/contributions", {
          params: { query: { status, limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE } },
        }),
      ),
  });
}
