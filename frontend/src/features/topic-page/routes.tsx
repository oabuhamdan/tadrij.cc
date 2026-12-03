/** The page of one topic of a path (`/roadmaps/:slug/:topic`); `roadmaps/:slug/contributions` ranks above it. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "roadmaps/:slug/:topic",
    lazy: async () => ({
      Component: (await import("./TopicPage")).TopicPage,
    }),
  },
];
