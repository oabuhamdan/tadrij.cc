/** Resends a contribution that needed changes (`POST /api/me/contributions/{id}/resend`), optionally edited, then refreshes the list and its counts. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { MY_CONTRIBUTIONS_KEY } from "./useMyContributions";

export type ContributionEdit = components["schemas"]["ContributionEdit"];

export function useResend(id: number) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (edit: ContributionEdit) =>
      ok(api.POST("/api/me/contributions/{contribution_id}/resend", { params: { path: { contribution_id: id } }, body: edit })),
    onSettled: () => client.invalidateQueries({ queryKey: [MY_CONTRIBUTIONS_KEY] }),
  });
}
