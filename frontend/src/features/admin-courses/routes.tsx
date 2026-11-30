/** The admin content route; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "admin/content",
    lazy: async () => ({
      Component: (await import("./AdminContentPage")).AdminContentPage,
    }),
  },
];
