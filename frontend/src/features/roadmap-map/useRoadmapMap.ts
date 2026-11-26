/** The map of one live path (`GET /api/paths/{slug}/map`). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { ApiError } from "../../api/ApiError";

export const PATH_NOT_FOUND = "path_not_found";

/** True when the API said the path is unknown, a draft or coming soon (one answer for all three). */
export function isPathNotFound(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    error.status === 404 &&
    error.code === PATH_NOT_FOUND
  );
}

/** Loads the map; a missing path is final, other failures are retried by the user, not silently. */
export function useRoadmapMap(slug: string, enabled = true) {
  return useQuery({
    queryKey: ["path-map", slug],
    enabled,
    queryFn: () =>
      ok(api.GET("/api/paths/{slug}/map", { params: { path: { slug } } })),
    retry: (count, error) => !isPathNotFound(error) && count < 1,
  });
}
