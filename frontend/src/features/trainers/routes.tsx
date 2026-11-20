/** The trainers directory route (`/trainers`); the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "trainers",
    lazy: async () => ({ Component: (await import("./TrainersPage")).TrainersPage }),
  },
];
