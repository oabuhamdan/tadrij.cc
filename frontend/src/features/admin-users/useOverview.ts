/** The platform statistics (`GET /api/admin/overview`) for one period; the previous numbers stay while a new period loads. */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type Overview = components["schemas"]["Overview"];
export type OverviewKpi = components["schemas"]["Kpi"];
export type OverviewDays = components["schemas"]["OverviewDays"];

export const OVERVIEW_PERIODS: readonly OverviewDays[] = [7, 30, 90];
export const DEFAULT_PERIOD: OverviewDays = 30;

/** `enabled` stays false until the viewer is known to be an admin, so nobody else triggers the request. */
export function useOverview(days: OverviewDays, enabled: boolean) {
  return useQuery({
    queryKey: ["admin-overview", days],
    enabled,
    placeholderData: keepPreviousData,
    queryFn: () => ok(api.GET("/api/admin/overview", { params: { query: { days } } })),
  });
}
