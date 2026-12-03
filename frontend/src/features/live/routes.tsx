/** The live training routes: the list (`/live`), one session (`/live/:slug`) and the calendar (`/calendar`); pages load lazily and answer not-found while their section is hidden. */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [
  gatedRoute("live", "live", async () => (await import("./LiveTrainingPage")).LiveTrainingPage),
  gatedRoute("live/:slug", "live", async () => (await import("./LiveSessionPage")).LiveSessionPage),
  gatedRoute("calendar", "calendar", async () => (await import("./LiveCalendarPage")).LiveCalendarPage),
];
