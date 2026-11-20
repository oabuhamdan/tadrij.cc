/** The signed-in student's progress in one course, and the three writes that change it (track, finish, undo). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type CourseProgressData = components["schemas"]["CourseProgress"];

const progressKey = (slug: string) => ["course-progress", slug] as const;

/** `GET /api/courses/{slug}/tracking`; runs only for a signed-in viewer, so a visitor never calls it. */
export function useCourseProgress(slug: string, signedIn: boolean) {
  return useQuery({
    queryKey: progressKey(slug),
    queryFn: () =>
      ok(
        api.GET("/api/courses/{slug}/tracking", { params: { path: { slug } } }),
      ),
    enabled: signedIn,
    retry: false,
  });
}

/** Writes the server's answer into the cache: no optimistic guess. */
function useWriteProgress(slug: string) {
  const client = useQueryClient();
  return (progress: CourseProgressData) => {
    client.setQueryData(progressKey(slug), progress);
  };
}

/** `PUT /api/courses/{slug}/tracking`: start tracking (idempotent). */
export function useTrackCourse(slug: string) {
  const write = useWriteProgress(slug);
  return useMutation({
    mutationFn: () =>
      ok(
        api.PUT("/api/courses/{slug}/tracking", { params: { path: { slug } } }),
      ),
    onSuccess: write,
  });
}

/** Mark one lesson finished (`PUT`) or undo it (`DELETE`) on `.../lessons/{position}/finished`. */
export function useSetLessonFinished(slug: string) {
  const write = useWriteProgress(slug);
  return useMutation({
    mutationFn: ({
      position,
      finished,
    }: {
      position: number;
      finished: boolean;
    }) => {
      const params = { params: { path: { slug, position } } };
      return ok(
        finished
          ? api.PUT("/api/courses/{slug}/lessons/{position}/finished", params)
          : api.DELETE(
              "/api/courses/{slug}/lessons/{position}/finished",
              params,
            ),
      );
    },
    onSuccess: write,
  });
}
