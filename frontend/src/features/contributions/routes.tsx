/** The student's "My contributions" page (`/my/contributions`) and the public path contributions page (`/roadmaps/:slug/contributions`); both load lazily. */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [
  {
    path: "my/contributions",
    lazy: async () => ({ Component: (await import("./MyContributionsPage")).MyContributionsPage }),
  },
  gatedRoute("roadmaps/:slug/contributions", "community", async () => (await import("./PathContributionsPage")).PathContributionsPage),
];
