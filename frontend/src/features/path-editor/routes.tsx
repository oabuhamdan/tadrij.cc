/** The path editor route (O03), `/owner/editor`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "owner/editor",
    lazy: async () => ({ Component: (await import("./PathEditorPage")).PathEditorPage }),
  },
];
