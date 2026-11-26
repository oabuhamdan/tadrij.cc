/** The signed-in student's progress on one path (`GET /api/me/paths/{slug}/progress`). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { isPathNotFound } from "../roadmap-map/useRoadmapMap";

export const progressKey = (slug: string) => ["my-progress", slug] as const;

export function useProgress(slug: string, enabled: boolean) {
  return useQuery({
    queryKey: progressKey(slug),
    queryFn: () =>
      ok(api.GET("/api/me/paths/{slug}/progress", { params: { path: { slug } } })),
    enabled,
    retry: (count, error) => !isPathNotFound(error) && count < 1,
  });
}
