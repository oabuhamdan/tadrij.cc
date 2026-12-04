/** `/sponsors`: the page that invites people and companies to back the platform (feature `sponsors`). */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "sponsors",
    lazy: async () => ({ Component: (await import("./SponsorsPage")).SponsorsPage }),
  },
];
