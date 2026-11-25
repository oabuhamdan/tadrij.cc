/** The live training routes: the list (`/live`) and one session (`/live/:slug`); pages load lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "live",
    lazy: async () => ({
      Component: (await import("./LiveTrainingPage")).LiveTrainingPage,
    }),
  },
  {
    path: "live/:slug",
    lazy: async () => ({
      Component: (await import("./LiveSessionPage")).LiveSessionPage,
    }),
  },
];
