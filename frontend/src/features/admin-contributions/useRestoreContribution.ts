/** Restore a hidden contribution; the table, the cards and the reports refresh from the server. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { CARDS_KEY } from "./useContribCards";
import { TABLE_KEY } from "./useAdminContributions";
import { REPORTS_KEY } from "./useAdminReports";

/** `POST /api/admin/contributions/{id}/restore`: hiding is never permanent. */
export function useRestoreContribution() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) =>
      ok(api.POST("/api/admin/contributions/{contribution_id}/restore", { params: { path: { contribution_id: id } } })),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: TABLE_KEY });
      void client.invalidateQueries({ queryKey: CARDS_KEY });
      void client.invalidateQueries({ queryKey: REPORTS_KEY });
      void client.invalidateQueries({ queryKey: ["admin-overview"] });
    },
  });
}
