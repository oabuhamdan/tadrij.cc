/** One tab of a path's review queue (`GET /api/owner/paths/{slug}/review`), 20 rows a page; counts and numbers come with every page. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { QueueTab } from "./reviewTypes";

export const REVIEW_QUEUE_KEY = "review-queue";
const PAGE_SIZE = 20;

export function useReviewQueue(slug: string, tab: QueueTab) {
  return useInfiniteQuery({
    queryKey: [REVIEW_QUEUE_KEY, slug, tab],
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(api.GET("/api/owner/paths/{slug}/review", { params: { path: { slug }, query: { tab, limit: PAGE_SIZE, offset: pageParam } } })),
    getNextPageParam: (last) => {
      const next = last.offset + last.limit;
      return last.items.length > 0 && next < last.total ? next : undefined;
    },
  });
}
