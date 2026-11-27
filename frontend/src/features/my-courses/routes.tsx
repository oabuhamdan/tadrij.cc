/** The student's course list `/my/courses`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "my/courses",
    lazy: async () => ({
      Component: (await import("./MyCoursesPage")).MyCoursesPage,
    }),
  },
];
