/** Hide, keep and undo (reopen) a report; the answer replaces the cached row at once. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { REPORTS_KEY, type AdminReport, type AdminReportPage } from "./useAdminReports";

export type ReportAction = "hide" | "keep" | "reopen";

function send(action: ReportAction, id: number): Promise<AdminReport> {
  const params = { params: { path: { report_id: id } } };
  if (action === "hide") return ok(api.POST("/api/admin/reports/{report_id}/hide", params));
  if (action === "keep") return ok(api.POST("/api/admin/reports/{report_id}/keep", params));
  return ok(api.POST("/api/admin/reports/{report_id}/reopen", params));
}

/** The page with the answered report in place of its old row, and the open count moved by the difference. */
export function withUpdated(page: AdminReportPage, updated: AdminReport): AdminReportPage {
  const before = page.items.find((item) => item.id === updated.id);
  if (!before) return page;
  const delta = Number(updated.state === "open") - Number(before.state === "open");
  return { ...page, open: page.open + delta, items: page.items.map((item) => (item.id === updated.id ? updated : item)) };
}

/**
 * One mutation for the three actions. Hiding or reopening changes every report of the same
 * contribution, so the list is refetched after the row is replaced.
 */
export function useResolveReport() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ action, id }: { action: ReportAction; id: number }) => send(action, id),
    onSuccess: (report) => {
      client.setQueryData<AdminReportPage>(REPORTS_KEY, (page) => (page ? withUpdated(page, report) : page));
      void client.invalidateQueries({ queryKey: REPORTS_KEY });
      void client.invalidateQueries({ queryKey: ["admin-overview"] });
    },
  });
}
