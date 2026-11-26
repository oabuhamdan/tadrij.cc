/** The student's roadmap page `/my/roadmap`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "my/roadmap",
    lazy: async () => ({
      Component: (await import("./MyRoadmapPage")).MyRoadmapPage,
    }),
  },
];
