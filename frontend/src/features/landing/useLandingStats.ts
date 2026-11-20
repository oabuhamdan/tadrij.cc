/** The platform's real numbers for Home (`GET /api/landing/stats`): open paths, stops and trainers. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type LandingStats = components["schemas"]["LandingStats"];

export function useLandingStats() {
  return useQuery({
    queryKey: ["landing", "stats"],
    queryFn: () => ok(api.GET("/api/landing/stats")),
    retry: false,
  });
}
