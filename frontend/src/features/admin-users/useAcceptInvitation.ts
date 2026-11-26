/** Accepts a trainer invitation (`POST /api/trainer-invitations/accept`); the token travels only in this body. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { VIEWER_QUERY_KEY } from "../../app/shell";

/** On success the viewer is fetched again: the account now holds the trainer role. */
export function useAcceptInvitation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (token: string) => ok(api.POST("/api/trainer-invitations/accept", { body: { token } })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: VIEWER_QUERY_KEY }),
  });
}
