/** The courses routes; each page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "courses",
    lazy: async () => ({
      Component: (await import("./CoursesPage")).CoursesPage,
    }),
  },
  {
    path: "courses/:slug",
    lazy: async () => ({
      Component: (await import("./CoursePage")).CoursePage,
    }),
  },
];
