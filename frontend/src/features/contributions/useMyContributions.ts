/** My contributions (`GET /api/me/contributions`) for one tab, 20 rows a page; the counts come with every page. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { Tab } from "./statusGroup";

export const MY_CONTRIBUTIONS_KEY = "my-contributions";
const PAGE_SIZE = 20;

export function useMyContributions(status: Tab) {
  return useInfiniteQuery({
    queryKey: [MY_CONTRIBUTIONS_KEY, status],
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(api.GET("/api/me/contributions", { params: { query: { status, limit: PAGE_SIZE, offset: pageParam } } })),
    getNextPageParam: (last) => {
      const next = last.offset + last.limit;
      return last.items.length > 0 && next < last.total ? next : undefined;
    },
  });
}
