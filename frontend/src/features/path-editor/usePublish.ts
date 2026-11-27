/** Publishes the path (`POST /api/owner/paths/{slug}/publish`): stamps the review and clears the unpublished chip, then refreshes the overview. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { pathEditorKey } from "./usePathEditor";

export function usePublish(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => ok(api.POST("/api/owner/paths/{slug}/publish", { params: { path: { slug } } })),
    onSuccess: () => client.invalidateQueries({ queryKey: pathEditorKey(slug) }),
  });
}
