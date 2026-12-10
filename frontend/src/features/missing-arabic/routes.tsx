/** `/missing-arabic`: the public list of English-only resources (feature `missing-arabic`). */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "missing-arabic",
    lazy: async () => ({ Component: (await import("./MissingArabicPage")).MissingArabicPage }),
  },
];
