/** The courses routes; each page loads lazily and answers not-found while the section is hidden. */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [
  gatedRoute("courses", "courses", async () => (await import("./CoursesPage")).CoursesPage),
  gatedRoute("courses/:slug", "courses", async () => (await import("./CoursePage")).CoursePage),
];
