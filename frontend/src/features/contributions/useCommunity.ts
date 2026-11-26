/**
 * Accepted contributions of one topic level (`GET /api/paths/{slug}/contributions`), paged by
 * "Show more". Paging stops on an empty page, never on `total`: rows dropped for an invalid link
 * can make `total` larger than what the pages return.
 */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { DEPTHS, type Depth } from "../../design-system";
import type { CommunityPageData } from "./types";

export const PAGE_SIZE = 12;

/** The API numbers levels 1 to 3. */
export function depthNumber(depth: Depth): number {
  return DEPTHS.indexOf(depth) + 1;
}

/** Cache key of the list; `signedIn` is part of it because `voted` and `mine` depend on the viewer. */
export function communityKey(pathSlug: string, topicSlug: string | null, depth: Depth | null, signedIn: boolean) {
  return ["community", pathSlug, topicSlug, depth === null ? null : depthNumber(depth), signedIn] as const;
}

/** The offset of the page after `last`, or undefined when there is nothing more to fetch. */
export function nextOffset(last: CommunityPageData): number | undefined {
  if (last.items.length === 0) return undefined;
  const next = last.offset + last.limit;
  return next < last.total ? next : undefined;
}

/** `topicSlug` and `depth` are null on the path's contributions page: every topic and level. */
export function useCommunity(pathSlug: string, topicSlug: string | null, depth: Depth | null, signedIn: boolean) {
  return useInfiniteQuery({
    queryKey: communityKey(pathSlug, topicSlug, depth, signedIn),
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/paths/{slug}/contributions", {
          params: {
            path: { slug: pathSlug },
            query: {
              topic: topicSlug ?? undefined,
              depth: depth === null ? undefined : depthNumber(depth),
              limit: PAGE_SIZE,
              offset: pageParam,
            },
          },
        }),
      ),
    getNextPageParam: nextOffset,
  });
}
