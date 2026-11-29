/** The student's dashboard `/dashboard`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "dashboard",
    lazy: async () => ({
      Component: (await import("./DashboardPage")).DashboardPage,
    }),
  },
];
