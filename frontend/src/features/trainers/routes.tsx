/** The trainers routes: the directory (`/trainers`) and a profile (`/trainers/:slug`); pages load lazily and answer not-found while the section is hidden. */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [
  gatedRoute("trainers", "trainers", async () => (await import("./TrainersPage")).TrainersPage),
  gatedRoute("trainers/:slug", "trainers", async () => (await import("./TrainerProfilePage")).TrainerProfilePage),
];
