/** The AI path tokens of the admin page: list, issue and revoke (roadmap item 28, feature ai-tokens). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AiToken = components["schemas"]["TokenRow"];
export type IssuedToken = components["schemas"]["IssuedToken"];
export type TokenIssueForm = components["schemas"]["TokenIssueForm"];

const TOKENS_KEY = ["admin-ai-paths-tokens"] as const;
const PAGE_SIZE = 50;

/** The newest tokens (one page of 50); `enabled` waits for the viewer to be an admin. */
export function useAiTokens(enabled: boolean) {
  return useQuery({
    queryKey: TOKENS_KEY,
    enabled,
    queryFn: () => ok(api.GET("/api/admin/ai-paths/tokens", { params: { query: { limit: PAGE_SIZE } } })),
  });
}

/** Issues a token and refreshes the list. The secret must not outlive the dialog: `gcTime: 0` drops the mutation from the cache as soon as nothing observes it. */
export function useIssueToken() {
  const client = useQueryClient();
  return useMutation({
    gcTime: 0,
    mutationFn: (form: TokenIssueForm) => ok(api.POST("/api/admin/ai-paths/tokens", { body: form })),
    onSuccess: () => client.invalidateQueries({ queryKey: TOKENS_KEY }),
  });
}

/** Revokes one token (revoking twice is fine) and refreshes the list. */
export function useRevokeToken() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (id: number) => {
      await api.DELETE("/api/admin/ai-paths/tokens/{token_id}", { params: { path: { token_id: id } } });
    },
    onSuccess: () => client.invalidateQueries({ queryKey: TOKENS_KEY }),
  });
}
