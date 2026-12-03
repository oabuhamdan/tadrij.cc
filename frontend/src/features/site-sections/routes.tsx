/** The admin page "Site sections" (`/admin/sections`); loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "admin/sections",
    lazy: async () => ({
      Component: (await import("./AdminSectionsPage")).AdminSectionsPage,
    }),
  },
];
