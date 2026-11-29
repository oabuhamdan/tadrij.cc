/** Writes on a level's resources: create, replace and delete. Each refreshes the topic and the overview (ring, chips, header counts) once it is done. */
import { useMutation } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { Depth } from "./levelRules";
import type { ResourceBody } from "./resourceRules";
import { useRefresh } from "./useTopicEditor";

/** `POST .../levels/{depth}/resources`: appends a resource and answers with it. */
export function useCreateResource(slug: string, topic: string, depth: Depth) {
  const refresh = useRefresh(slug, topic);
  return useMutation({
    mutationFn: (body: ResourceBody) =>
      ok(
        api.POST("/api/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}/resources", {
          params: { path: { slug, topic_slug: topic, depth } },
          body,
        }),
      ),
    onSuccess: refresh,
  });
}

/** `PUT .../resources/{id}`: replaces the resource's fields, steps and links. */
export function useReplaceResource(slug: string, topic: string, depth: Depth, id: number) {
  const refresh = useRefresh(slug, topic);
  return useMutation({
    mutationFn: (body: ResourceBody) =>
      ok(
        api.PUT("/api/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}/resources/{resource_id}", {
          params: { path: { slug, topic_slug: topic, depth, resource_id: id } },
          body,
        }),
      ),
    onSuccess: refresh,
  });
}

/** `DELETE .../resources/{id}`: removes the resource; later ones move up. */
export function useDeleteResource(slug: string, topic: string, depth: Depth, id: number) {
  const refresh = useRefresh(slug, topic);
  return useMutation({
    mutationFn: () =>
      ok(
        api.DELETE("/api/owner/paths/{slug}/topics/{topic_slug}/levels/{depth}/resources/{resource_id}", {
          params: { path: { slug, topic_slug: topic, depth, resource_id: id } },
        }),
      ),
    onSuccess: refresh,
  });
}
