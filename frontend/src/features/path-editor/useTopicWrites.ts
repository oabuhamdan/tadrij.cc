/** The three topic writes of the map (add, rename or move, delete). Each refreshes the editor overview so the header numbers and tab counts stay true. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { pathEditorKey } from "./usePathEditor";

type CreateBody = components["schemas"]["CreateTopicBody"];
type UpdateBody = components["schemas"]["UpdateTopicBody"];

function useRefresh(slug: string): () => Promise<void> {
  const client = useQueryClient();
  return () => client.invalidateQueries({ queryKey: pathEditorKey(slug) });
}

/** `POST .../topics`: resolves with the new node. */
export function useCreateTopic(slug: string) {
  const refresh = useRefresh(slug);
  return useMutation({
    mutationFn: (body: CreateBody) =>
      ok(api.POST("/api/owner/paths/{slug}/topics", { params: { path: { slug } }, body })),
    onSuccess: refresh,
  });
}

/** `PATCH .../topics/{topic}`: a new title and/or what it comes after. */
export function useUpdateTopic(slug: string, topic: string) {
  const refresh = useRefresh(slug);
  return useMutation({
    mutationFn: (body: UpdateBody) =>
      ok(
        api.PATCH("/api/owner/paths/{slug}/topics/{topic_slug}", {
          params: { path: { slug, topic_slug: topic } },
          body,
        }),
      ),
    onSuccess: refresh,
  });
}

/** `DELETE .../topics/{topic}`; the server refuses while the topic has followers, progress or open contributions. */
export function useDeleteTopic(slug: string, topic: string) {
  const refresh = useRefresh(slug);
  return useMutation({
    mutationFn: () =>
      ok(
        api.DELETE("/api/owner/paths/{slug}/topics/{topic_slug}", {
          params: { path: { slug, topic_slug: topic } },
        }),
      ),
    onSuccess: refresh,
  });
}

/** `PUT .../topics/{topic}/positions/{depth}` gives a topic its own place at one depth (depth-maps). */
export function useSetPosition(slug: string) {
  const refresh = useRefresh(slug);
  return useMutation({
    mutationFn: (args: { topic: string; depth: number; map_x: number; map_y: number }) =>
      ok(
        api.PUT("/api/owner/paths/{slug}/topics/{topic_slug}/positions/{depth}", {
          params: { path: { slug, topic_slug: args.topic, depth: args.depth } },
          body: { map_x: args.map_x, map_y: args.map_y },
        }),
      ),
    onSuccess: refresh,
  });
}

/** `DELETE .../topics/{topic}/positions/{depth}` returns a topic to its base place at that depth. */
export function useResetPosition(slug: string) {
  const refresh = useRefresh(slug);
  return useMutation({
    mutationFn: (args: { topic: string; depth: number }) =>
      ok(
        api.DELETE("/api/owner/paths/{slug}/topics/{topic_slug}/positions/{depth}", {
          params: { path: { slug, topic_slug: args.topic, depth: args.depth } },
        }),
      ),
    onSuccess: refresh,
  });
}
