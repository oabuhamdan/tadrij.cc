/** The review queue route (O06), `/owner/contributions`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "owner/contributions",
    lazy: async () => ({ Component: (await import("./ReviewPage")).ReviewPage }),
  },
];
