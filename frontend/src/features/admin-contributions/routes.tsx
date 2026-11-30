/** The admin contributions route; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "admin/contributions",
    lazy: async () => ({
      Component: (await import("./AdminContributionsPage")).AdminContributionsPage,
    }),
  },
];
