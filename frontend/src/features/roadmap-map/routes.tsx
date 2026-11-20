/** The map of one path (`/roadmaps/:slug`); the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "roadmaps/:slug",
    lazy: async () => ({
      Component: (await import("./RoadmapMapPage")).RoadmapMapPage,
    }),
  },
];
