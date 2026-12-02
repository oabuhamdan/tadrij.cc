/** The public progress card `/p/:token`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "p/:token",
    lazy: async () => ({
      Component: (await import("./ProgressCardPage")).ProgressCardPage,
    }),
  },
];
