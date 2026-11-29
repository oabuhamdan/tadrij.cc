/** The two writes of the queue: one decision and its undo. Both refresh every tab of the queue, win or lose. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { REVIEW_QUEUE_KEY } from "./useReviewQueue";
import type { ReviewDecision } from "./reviewTypes";

export function useDecide(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, decision, note }: { id: number; decision: ReviewDecision; note: string | null }) =>
      ok(
        api.POST("/api/owner/paths/{slug}/review/{contribution_id}/decision", {
          params: { path: { slug, contribution_id: id } },
          body: { decision, note },
        }),
      ),
    onSettled: () => client.invalidateQueries({ queryKey: [REVIEW_QUEUE_KEY, slug] }),
  });
}

export function useUndo(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) =>
      ok(
        api.POST("/api/owner/paths/{slug}/review/{contribution_id}/undo", {
          params: { path: { slug, contribution_id: id } },
        }),
      ),
    onSettled: () => client.invalidateQueries({ queryKey: [REVIEW_QUEUE_KEY, slug] }),
  });
}
