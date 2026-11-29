/** The owner's live sessions of one path: list, schedule options and the schedule, edit and cancel writes. */
import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type OwnerSession = components["schemas"]["OwnerLiveSession"];
export type ScheduleBody = components["schemas"]["OwnerLiveScheduleBody"];
export type ChangeBody = components["schemas"]["OwnerLiveChangeBody"];
export type TopicOption = components["schemas"]["OwnerLiveTopicOption"];
export type Level = NonNullable<OwnerSession["level"]>;

export const OWNER_LIVE_KEY = "owner-live";
/** Sessions per list request (the API allows 50). */
export const PAGE_SIZE = 50;

/** Sessions of the path, `PAGE_SIZE` at a time (not ended first, then ended). */
export function useOwnerSessions(slug: string) {
  return useInfiniteQuery({
    queryKey: [OWNER_LIVE_KEY, slug, "sessions"],
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/owner/paths/{slug}/live/sessions", {
          params: {
            path: { slug },
            query: { limit: PAGE_SIZE, offset: pageParam },
          },
        }),
      ),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}

/** Topics of the path and their written levels, for the form's select. */
export function useScheduleOptions(slug: string) {
  return useQuery({
    queryKey: [OWNER_LIVE_KEY, slug, "options"],
    queryFn: () =>
      ok(
        api.GET("/api/owner/paths/{slug}/live/options", {
          params: { path: { slug } },
        }),
      ),
  });
}

/** A change shows at once on the owner's list and on the pages students read (design note n_O05). */
function refreshEverywhere(
  client: QueryClient,
  slug: string,
): Promise<unknown> {
  void client.invalidateQueries({ queryKey: ["live"] });
  void client.invalidateQueries({ queryKey: ["my-live"] });
  return client.invalidateQueries({
    queryKey: [OWNER_LIVE_KEY, slug, "sessions"],
  });
}

/** Schedules a session on the path. */
export function useScheduleSession(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: ScheduleBody) =>
      ok(
        api.POST("/api/owner/paths/{slug}/live/sessions", {
          params: { path: { slug } },
          body,
        }),
      ),
    onSuccess: () => refreshEverywhere(client, slug),
  });
}

/** Edits one session. */
export function useUpdateSession(slug: string, sessionSlug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: ChangeBody) =>
      ok(
        api.PATCH("/api/owner/paths/{slug}/live/sessions/{session_slug}", {
          params: { path: { slug, session_slug: sessionSlug } },
          body,
        }),
      ),
    onSuccess: () => refreshEverywhere(client, slug),
  });
}

/** Cancels one session. */
export function useCancelSession(slug: string, sessionSlug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      ok(
        api.DELETE("/api/owner/paths/{slug}/live/sessions/{session_slug}", {
          params: { path: { slug, session_slug: sessionSlug } },
        }),
      ),
    onSuccess: () => refreshEverywhere(client, slug),
  });
}

/** Adds or replaces the recording link of an ended session. */
export function useSetRecording(slug: string, sessionSlug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (recordingUrl: string) =>
      ok(
        api.PUT(
          "/api/owner/paths/{slug}/live/sessions/{session_slug}/recording",
          {
            params: { path: { slug, session_slug: sessionSlug } },
            body: { recording_url: recordingUrl },
          },
        ),
      ),
    onSuccess: () => refreshEverywhere(client, slug),
  });
}

/** Removes the recording link of a session. */
export function useClearRecording(slug: string, sessionSlug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      ok(
        api.DELETE(
          "/api/owner/paths/{slug}/live/sessions/{session_slug}/recording",
          { params: { path: { slug, session_slug: sessionSlug } } },
        ),
      ),
    onSuccess: () => refreshEverywhere(client, slug),
  });
}
