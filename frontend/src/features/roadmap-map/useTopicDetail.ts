/** One topic of a live path (`GET /api/paths/{slug}/topics/{topic_slug}`), loaded only while a topic is selected. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { ApiError } from "../../api/ApiError";

/** True when the API says this path has no such topic. */
export function isTopicNotFound(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    error.status === 404 &&
    error.code === "topic_not_found"
  );
}

export function useTopicDetail(pathSlug: string, topicSlug: string) {
  return useQuery({
    queryKey: ["topic-detail", pathSlug, topicSlug],
    queryFn: () =>
      ok(
        api.GET("/api/paths/{slug}/topics/{topic_slug}", {
          params: { path: { slug: pathSlug, topic_slug: topicSlug } },
        }),
      ),
    retry: (count, error) => !isTopicNotFound(error) && count < 1,
  });
}
