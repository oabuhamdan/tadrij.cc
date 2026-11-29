/** The student's dashboard (`GET /api/me/dashboard`); refetched on every visit so progress made elsewhere shows. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type DashboardData = components["schemas"]["Dashboard"];
export type FocusData = components["schemas"]["Focus"];
export type StopData = components["schemas"]["Stop"];
export type PathRowData = components["schemas"]["PathRow"];
export type DeeperData = components["schemas"]["Deeper"];

/** `enabled` is false until the viewer is known to be a student. */
export function useDashboard(enabled: boolean) {
  return useQuery({
    queryKey: ["dashboard"],
    enabled,
    queryFn: () => ok(api.GET("/api/me/dashboard")),
  });
}
