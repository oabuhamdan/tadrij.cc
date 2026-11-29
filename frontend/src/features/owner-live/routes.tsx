/** The owner's live sessions route (O05), `/owner/live`; the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "owner/live",
    lazy: async () => ({
      Component: (await import("./OwnerLivePage")).OwnerLivePage,
    }),
  },
];
