/** Sets or clears the viewer's useful vote with an optimistic update that rolls back on error. */
import {
  useMutation,
  useQueryClient,
  type InfiniteData,
  type QueryKey,
} from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { CommunityContributionData, CommunityPageData } from "./types";

interface VoteInput {
  id: number;
  on: boolean;
}

type Cache = InfiniteData<CommunityPageData, number>;

/** The cached pages with one contribution's vote state replaced. */
function withVote(
  cache: Cache | undefined,
  id: number,
  vote: Pick<CommunityContributionData, "voted" | "useful_count">,
) {
  if (!cache) return cache;
  return {
    ...cache,
    pages: cache.pages.map((page) => ({
      ...page,
      items: page.items.map((item) =>
        item.id === id ? { ...item, ...vote } : item,
      ),
    })),
  };
}

export function useUsefulVote(queryKey: QueryKey) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, on }: VoteInput) => {
      const params = { params: { path: { contribution_id: id } } };
      return ok(
        on
          ? api.PUT("/api/contributions/{contribution_id}/useful", params)
          : api.DELETE("/api/contributions/{contribution_id}/useful", params),
      );
    },
    onMutate: async (input) => {
      await client.cancelQueries({ queryKey });
      const before = client.getQueryData<Cache>(queryKey);
      const item = before?.pages
        .flatMap((page) => page.items)
        .find((row) => row.id === input.id);
      if (item) {
        const count = Math.max(item.useful_count + (input.on ? 1 : -1), 0);
        client.setQueryData<Cache>(
          queryKey,
          withVote(before, input.id, { voted: input.on, useful_count: count }),
        );
      }
      return { before };
    },
    onError: (_error, _input, context) => {
      client.setQueryData(queryKey, context?.before);
    },
    onSuccess: (state, { id }) => {
      client.setQueryData<Cache>(queryKey, (cache) =>
        withVote(cache, id, state),
      );
    },
  });
}
