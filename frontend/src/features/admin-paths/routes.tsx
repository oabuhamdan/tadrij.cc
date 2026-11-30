/** The admin paths route; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "admin/paths",
    lazy: async () => ({
      Component: (await import("./AdminPathsPage")).AdminPathsPage,
    }),
  },
];
