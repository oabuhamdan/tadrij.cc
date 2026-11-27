/** The student's live sessions `/my/live`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "my/live",
    lazy: async () => ({
      Component: (await import("./MyLivePage")).MyLivePage,
    }),
  },
];
