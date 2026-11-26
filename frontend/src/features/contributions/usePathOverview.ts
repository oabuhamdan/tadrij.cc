/** Numbers, top contributors and topic filters of a path's contributions page (`GET /api/paths/{slug}/contributions/overview`). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { isPathNotFound } from "../roadmap-map/useRoadmapMap";

export type PathOverviewData = components["schemas"]["PathOverview"];

/** A missing path is final; other failures are retried by the user. */
export function usePathOverview(slug: string) {
  return useQuery({
    queryKey: ["contributions-overview", slug],
    queryFn: () => ok(api.GET("/api/paths/{slug}/contributions/overview", { params: { path: { slug } } })),
    retry: (count, error) => !isPathNotFound(error) && count < 1,
  });
}
