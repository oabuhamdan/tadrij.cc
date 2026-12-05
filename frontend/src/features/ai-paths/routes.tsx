/** The admin page "AI path creation" (`/admin/ai-paths`); loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "admin/ai-paths",
    lazy: async () => ({
      Component: (await import("./AiPathsPage")).AiPathsPage,
    }),
  },
];
