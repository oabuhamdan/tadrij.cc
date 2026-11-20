/** The trainers routes: the directory (`/trainers`) and a profile (`/trainers/:slug`); pages load lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "trainers",
    lazy: async () => ({
      Component: (await import("./TrainersPage")).TrainersPage,
    }),
  },
  {
    path: "trainers/:slug",
    lazy: async () => ({
      Component: (await import("./TrainerProfilePage")).TrainerProfilePage,
    }),
  },
];
