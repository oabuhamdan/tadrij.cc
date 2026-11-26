/** The student's "My contributions" page (`/my/contributions`); loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "my/contributions",
    lazy: async () => ({ Component: (await import("./MyContributionsPage")).MyContributionsPage }),
  },
];
