/** One published course with its lessons (`GET /api/courses/{slug}`); an unknown slug fails with `course_not_found`. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type CourseDetailData = components["schemas"]["CourseDetail"];
export type LessonData = components["schemas"]["LessonItem"];

export function useCourse(slug: string) {
  return useQuery({
    queryKey: ["course", slug],
    queryFn: () =>
      ok(api.GET("/api/courses/{slug}", { params: { path: { slug } } })),
    retry: false,
  });
}
