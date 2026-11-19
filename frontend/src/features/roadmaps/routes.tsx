/** The Roadmaps catalogue route (`/roadmaps`); the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "roadmaps",
    lazy: async () => ({ Component: (await import("./RoadmapsPage")).RoadmapsPage }),
  },
];
