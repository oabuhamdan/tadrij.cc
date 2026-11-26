/** The student's "My contributions" page (`/my/contributions`) and the public path contributions page (`/roadmaps/:slug/contributions`); both load lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "my/contributions",
    lazy: async () => ({ Component: (await import("./MyContributionsPage")).MyContributionsPage }),
  },
  {
    path: "roadmaps/:slug/contributions",
    lazy: async () => ({ Component: (await import("./PathContributionsPage")).PathContributionsPage }),
  },
];
