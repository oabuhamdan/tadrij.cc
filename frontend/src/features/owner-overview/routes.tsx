/** The owner overview (O01), `/owner`, and the path students page (O02), `/owner/students`; pages load lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "owner",
    lazy: async () => ({ Component: (await import("./OverviewPage")).OverviewPage }),
  },
  {
    path: "owner/students",
    lazy: async () => ({ Component: (await import("./StudentsPage")).StudentsPage }),
  },
];
