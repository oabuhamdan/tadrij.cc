/** The English-only resources of live paths (`GET /api/missing-arabic`), 50 at a time; `pathSlug` keeps one path; `enabled` false waits. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type MissingArabicItem = components["schemas"]["MissingArabicItem"];
const PAGE_SIZE = 50;

export function useMissingArabic(pathSlug?: string, enabled = true) {
  return useInfiniteQuery({
    enabled,
    queryKey: ["missing-arabic", pathSlug ?? null],
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/missing-arabic", {
          params: { query: { limit: PAGE_SIZE, offset: pageParam, path: pathSlug } },
        }),
      ),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
