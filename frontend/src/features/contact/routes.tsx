/** `/contact`: the Contact Us page (P11). */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "contact",
    lazy: async () => ({ Component: (await import("./ContactPage")).ContactPage }),
  },
];
