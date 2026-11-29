/** The topic's three levels (`GET .../topics/{topic}/editor`) and the writes on them (put and delete a level). Writes refresh both this topic and the overview, so chips, stripes and header counts stay true. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import type { Depth, LevelBody } from "./levelRules";
import { pathEditorKey } from "./usePathEditor";

export type TopicEditor = components["schemas"]["TopicEditorOut"];

export const topicEditorKey = (slug: string, topic: string) => ["topic-editor", slug, topic] as const;

export function useTopicEditor(slug: string, topic: string) {
  return useQuery({
    queryKey: topicEditorKey(slug, topic),
    queryFn: () =>
      ok(
        api.GET("/api/owner/paths/{slug}/topics/{topic_slug}/editor", {
          params: { path: { slug, topic_slug: topic } },
        }),
      ),
  });
}

/** Refreshes this topic's editor data and the overview after a write. */
export function useRefresh(slug: string, topic: string): () => Promise<void> {
  const client = useQueryClient();
  return async () => {
    await Promise.all([
      client.invalidateQueries({ queryKey: topicEditorKey(slug, topic) }),
      client.invalidateQueries({ queryKey: pathEditorKey(slug) }),
    ]);
  };
}

/** `PUT .../levels/{depth}`: offers the level or updates it; the checklist is replaced. */
export function usePutLevel(slug: string, topic: string, depth: Depth) {
  const refresh = useRefresh(slug, topic);
  return useMutation({
    mutationFn: (body: LevelBody) =>
      ok(
        api.PUT("/api/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}", {
          params: { path: { slug, topic_slug: topic, depth } },
          body,
        }),
      ),
    onSuccess: refresh,
  });
}

/** `DELETE .../levels/{depth}`: turns the level off; refused while a deeper level exists, or learners or contributions touch it. */
export function useDeleteLevel(slug: string, topic: string, depth: Depth) {
  const refresh = useRefresh(slug, topic);
  return useMutation({
    mutationFn: () =>
      ok(
        api.DELETE("/api/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}", {
          params: { path: { slug, topic_slug: topic, depth } },
        }),
      ),
    onSuccess: refresh,
  });
}
