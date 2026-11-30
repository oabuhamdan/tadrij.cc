/** Reports one accepted contribution to the admins (`POST /api/community/contributions/{id}/report`). */
import { useMutation } from "@tanstack/react-query";
import { api, ok } from "../../api/client";

export function useReportContribution(contributionId: number) {
  return useMutation({
    mutationFn: (reason: string) =>
      ok(
        api.POST("/api/community/contributions/{contribution_id}/report", {
          params: { path: { contribution_id: contributionId } },
          body: { reason },
        }),
      ),
  });
}
