/** The student's registered sessions and missed recordings (`GET /api/me/live/*`), 10 at a time. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type MyLiveSessionData = components["schemas"]["MyLiveSession"];
type Page = components["schemas"]["MyLiveSessionsPage"];
const PAGE_SIZE = 10;

export const MY_LIVE_KEY = "my-live";

function nextOffset(last: Page): number | undefined {
  const loaded = last.offset + last.items.length;
  return last.items.length > 0 && loaded < last.total ? loaded : undefined;
}

/** Sessions the student registered for that have not ended. `enabled` is false until the viewer is a student. */
export function useMyRegistrations(enabled: boolean) {
  return useInfiniteQuery({
    queryKey: [MY_LIVE_KEY, "registrations"],
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/me/live/registrations", {
          params: { query: { limit: PAGE_SIZE, offset: pageParam } },
        }),
      ),
    getNextPageParam: nextOffset,
  });
}

/** Ended registered sessions with a recording. */
export function useMyRecordings(enabled: boolean) {
  return useInfiniteQuery({
    queryKey: [MY_LIVE_KEY, "recordings"],
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/me/live/recordings", {
          params: { query: { limit: PAGE_SIZE, offset: pageParam } },
        }),
      ),
    getNextPageParam: nextOffset,
  });
}
