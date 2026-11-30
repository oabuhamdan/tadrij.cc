/** The reports of contributions (`GET /api/admin/reports`): open ones first, then the newest. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AdminReport = components["schemas"]["AdminContribReport"];
export type AdminReportPage = components["schemas"]["AdminContribReportPage"];

export const REPORTS_KEY = ["admin-reports"] as const;
const PAGE_SIZE = 50;

/** One page of reports of every state; `enabled` waits for the viewer to be an admin. */
export function useAdminReports(enabled: boolean) {
  return useQuery({
    queryKey: REPORTS_KEY,
    enabled,
    queryFn: () =>
      ok(api.GET("/api/admin/reports", { params: { query: { state: "all", limit: PAGE_SIZE } } })),
  });
}
