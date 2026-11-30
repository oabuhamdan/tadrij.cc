/** Starts a draft path (`POST /api/admin/paths`) and refreshes the list that now holds it. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { PATHS_KEY } from "./useAdminPaths";

export type NewPath = components["schemas"]["AdminPathCreateForm"];

/** A new draft has no owner, so only the list, the overview and the owner list change. */
export function useCreatePath() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (form: NewPath) => ok(api.POST("/api/admin/paths", { body: form })),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: PATHS_KEY, exact: true });
      void client.invalidateQueries({ queryKey: ["admin-overview"] });
      void client.invalidateQueries({ queryKey: ["owner-paths"] });
    },
  });
}
