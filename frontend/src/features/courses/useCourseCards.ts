/** The catalogue of courses (`GET /api/courses`), optionally for one roadmap, loaded 12 at a time. */
import { useInfiniteQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type CourseCardData = components["schemas"]["CourseCard"];
const PAGE_SIZE = 12;

/** Pages of cards for `pathSlug` (all courses when null); the next page starts where the loaded cards end. */
export function useCourseCards(pathSlug: string | null) {
  return useInfiniteQuery({
    queryKey: ["courses", pathSlug],
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      ok(
        api.GET("/api/courses", {
          params: {
            query: {
              limit: PAGE_SIZE,
              offset: pageParam,
              ...(pathSlug ? { path: pathSlug } : {}),
            },
          },
        }),
      ),
    getNextPageParam: (last) => {
      const loaded = last.offset + last.items.length;
      return last.items.length > 0 && loaded < last.total ? loaded : undefined;
    },
  });
}
