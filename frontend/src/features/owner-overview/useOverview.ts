/** The owner overview of one path (`GET /api/owner/paths/{slug}/overview`); the numbers stay on screen while another period loads. */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type Overview = components["schemas"]["OwnerOverview"];
export type OverviewKpi = components["schemas"]["OwnerKpi"];
export type OverviewDays = components["schemas"]["OwnerOverviewDays"];
export type StopHealth = components["schemas"]["StopHealth"];
export type AttentionItem = components["schemas"]["AttentionItem"];

export const OVERVIEW_PERIODS: readonly OverviewDays[] = [7, 30, 90];
export const DEFAULT_PERIOD: OverviewDays = 30;

/** The `?days=` value, or 30 when missing or not one of the three periods. */
export function periodParam(value: string | null): OverviewDays {
  return OVERVIEW_PERIODS.find((days) => String(days) === value) ?? DEFAULT_PERIOD;
}

export function useOverview(slug: string, days: OverviewDays) {
  return useQuery({
    queryKey: ["owner-overview", slug, days],
    placeholderData: keepPreviousData,
    queryFn: () => ok(api.GET("/api/owner/paths/{slug}/overview", { params: { path: { slug }, query: { days } } })),
  });
}
