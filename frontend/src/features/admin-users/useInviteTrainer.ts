/** Sends a trainer invitation (`POST /api/admin/trainer-invitations`); the token never comes back. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type InviteForm = components["schemas"]["InviteForm"];

/** On success the unlinked-profile options are stale (the profile may now be spoken for). */
export function useInviteTrainer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: InviteForm) => ok(api.POST("/api/admin/trainer-invitations", { body })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-trainer-profiles"] }),
  });
}
