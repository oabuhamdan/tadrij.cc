/**
 * The title of the path an admin opened, from the path's editor overview (`GET /api/owner/paths/{slug}/editor`,
 * the same call and cache key as the path editor, so the editor page reads it from the cache). An unknown slug
 * answers 404 `path_not_found`.
 */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";

export function useAdminPathTitle(slug: string | null) {
  return useQuery({
    queryKey: ["path-editor", slug],
    enabled: slug !== null,
    queryFn: () => ok(api.GET("/api/owner/paths/{slug}/editor", { params: { path: { slug: slug ?? "" } } })),
  });
}
