/** The live sessions list (`GET /api/live/sessions`), the live path chips (`GET /api/live/paths`) and the next session. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type LiveSessionCardData = components["schemas"]["LiveSessionCard"];
export type LivePathData = components["schemas"]["LivePathRef"];

export type SessionWhen = "upcoming" | "past";

interface SessionsQuery {
  when: SessionWhen;
  /** Path slug filter. */
  path?: string;
  /** Trainer slug filter. */
  trainer?: string;
  limit?: number;
}

const DEFAULT_LIMIT = 100;

/** One page of sessions: upcoming ones (not yet ended) or ended ones that have a recording. */
export function useLiveSessions({
  when,
  path,
  trainer,
  limit = DEFAULT_LIMIT,
}: SessionsQuery) {
  return useQuery({
    queryKey: [
      "live",
      "sessions",
      when,
      path ?? "all",
      trainer ?? "all",
      limit,
    ],
    queryFn: () =>
      ok(
        api.GET("/api/live/sessions", {
          params: { query: { when, path, trainer, limit } },
        }),
      ),
  });
}

/** The soonest session that has not ended; never filtered by path (the hero ignores the chips). */
export function useNextSession() {
  const query = useLiveSessions({ when: "upcoming", limit: 1 });
  return { ...query, session: query.data?.items[0] };
}

/** The live paths that have sessions, in path order: the filter chips and the badge colours. */
export function useLivePaths() {
  return useQuery({
    queryKey: ["live", "paths"],
    queryFn: () => ok(api.GET("/api/live/paths")),
  });
}
