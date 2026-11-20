/** The live training routes: the list (`/live`); pages load lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "live",
    lazy: async () => ({
      Component: (await import("./LiveTrainingPage")).LiveTrainingPage,
    }),
  },
];
