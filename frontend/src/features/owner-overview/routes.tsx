/** The owner overview route (O01), `/owner`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "owner",
    lazy: async () => ({ Component: (await import("./OverviewPage")).OverviewPage }),
  },
];
