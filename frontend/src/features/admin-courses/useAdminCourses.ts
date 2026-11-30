/** The admin course list (`GET /api/admin/courses`), 20 at a time, with the per-status counts. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AdminCourse = components["schemas"]["AdminCourseRow"];
export type AdminCoursePage = components["schemas"]["AdminCoursePage"];

export const COURSES_KEY = ["admin-courses"] as const;
const PAGE_SIZE = 20;

/** Pages of courses of every status, waiting ones first; `enabled` waits for the viewer to be an admin. */
export function useAdminCourses(enabled: boolean) {
  return useInfiniteQuery({
    queryKey: COURSES_KEY,
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(api.GET("/api/admin/courses", { params: { query: { status: "all", limit: PAGE_SIZE, offset: pageParam } } })),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
