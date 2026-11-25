/** The live training routes: the list (`/live`), one session (`/live/:slug`) and the calendar (`/calendar`); pages load lazily. */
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
  {
    path: "calendar",
    lazy: async () => ({
      Component: (await import("./LiveCalendarPage")).LiveCalendarPage,
    }),
  },
];
