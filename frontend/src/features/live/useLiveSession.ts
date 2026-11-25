/** One session page (`GET /api/live/sessions/{slug}`) and the viewer's registration (`PUT` and `DELETE .../registration`). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { useNow } from "../../clock";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { countdownAt, inJoinWindow, needsReload } from "./countdown";

export type LiveSessionDetailData = components["schemas"]["LiveSessionDetail"];

const detailKey = (slug: string) => ["live", "session", slug] as const;

/** The session; an unknown slug rejects with an `ApiError` of status 404 (no retry). */
export function useLiveSession(slug: string) {
  return useQuery({
    queryKey: detailKey(slug),
    queryFn: () =>
      ok(api.GET("/api/live/sessions/{slug}", { params: { path: { slug } } })),
    retry: false,
  });
}

/** Register for or cancel the registration of the session, then reload its detail. */
export function useRegistration(slug: string) {
  const queryClient = useQueryClient();
  const refresh = () =>
    queryClient.invalidateQueries({ queryKey: detailKey(slug) });
  const register = useMutation({
    mutationFn: () =>
      ok(
        api.PUT("/api/live/sessions/{slug}/registration", {
          params: { path: { slug } },
        }),
      ),
    onSuccess: refresh,
  });
  const cancel = useMutation({
    mutationFn: () =>
      ok(
        api.DELETE("/api/live/sessions/{slug}/registration", {
          params: { path: { slug } },
        }),
      ),
    onSuccess: refresh,
  });
  return { register, cancel };
}

/**
 * Reloads the detail once when the clock crosses a boundary the server answers differently after:
 * the join window opens (the registered student then gets `join_url`) and the end (the recording).
 */
export function useRefetchAtBoundaries(
  detail: LiveSessionDetailData,
  refetch: () => unknown,
): void {
  const now = useNow().getTime();
  const starts = Date.parse(detail.starts_at);
  const ends = Date.parse(detail.ends_at);
  const windowOpen = inJoinWindow(starts, ends, now);
  const ended = countdownAt(starts, ends, now).phase === "ended";
  const latest = useRef({ detail, refetch });
  useEffect(() => {
    latest.current = { detail, refetch };
  });
  useEffect(() => {
    const { detail: current, refetch: reload } = latest.current;
    const viewer = current.viewer;
    const due = needsReload({
      windowOpen,
      registered: viewer?.registered ?? false,
      canJoin: viewer?.can_join ?? false,
      ended,
      status: current.status,
    });
    if (due) void reload();
  }, [windowOpen, ended]);
}
