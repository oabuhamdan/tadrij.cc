/** The catalogue of paths (`GET /api/paths`), loaded a page of 20 at a time. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type PathCardData = components["schemas"]["PathCard"];
const PAGE_SIZE = 20;

/** Pages of cards of one field (all fields when undefined); the next page starts where the loaded cards end, until `total` is reached. */
export function usePathCards(field: string | undefined, enabled: boolean) {
  return useInfiniteQuery({
    queryKey: ["paths", field ?? "all"],
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(api.GET("/api/paths", { params: { query: { field, limit: PAGE_SIZE, offset: pageParam } } })),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
