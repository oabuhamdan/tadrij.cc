/** The paths the signed-in account owns (`GET /api/owner/paths`), for every owner-panel page's path picker. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type OwnedPath = components["schemas"]["app__path_editor__schemas__OwnedPath"];

export const OWNER_PATHS_KEY = "owner-paths";

/** `enabled` stays false until the viewer is known to have the owner panel, so nobody else triggers the request. */
export function useOwnerPaths(enabled: boolean) {
  return useQuery({
    queryKey: [OWNER_PATHS_KEY],
    enabled,
    queryFn: () => ok(api.GET("/api/owner/paths", { params: { query: { limit: 50 } } })),
  });
}
