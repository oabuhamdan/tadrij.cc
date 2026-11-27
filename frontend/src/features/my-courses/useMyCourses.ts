/** One tab of the student's courses (`GET /api/me/courses`), loaded 10 at a time; the counts of both tabs ride along. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type MyCourseData = components["schemas"]["MyCourse"];
export type CourseStatus = "in_progress" | "completed";
const PAGE_SIZE = 10;

/** `enabled` is false until the viewer is known to be a student. */
export function useMyCourses(status: CourseStatus, enabled: boolean) {
  return useInfiniteQuery({
    queryKey: ["my-courses", status],
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/me/courses", {
          params: { query: { status, limit: PAGE_SIZE, offset: pageParam } },
        }),
      ),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
