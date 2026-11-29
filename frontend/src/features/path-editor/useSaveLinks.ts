/** Replaces the path's community links (`PUT /api/owner/paths/{slug}/links`) and refreshes the overview so the header and tab counts stay true. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { LinkDraft } from "./linkRules";
import { pathEditorKey } from "./usePathEditor";

export function useSaveLinks(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (links: LinkDraft[]) =>
      ok(
        api.PUT("/api/owner/paths/{slug}/links", {
          params: { path: { slug } },
          body: { links },
        }),
      ),
    onSuccess: () =>
      client.invalidateQueries({ queryKey: pathEditorKey(slug) }),
  });
}
