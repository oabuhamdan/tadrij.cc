/** `/privacy` and `/terms`: the legal pages (roadmap item 23, feature `legal`). */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "privacy",
    lazy: async () => ({ Component: (await import("./PrivacyPage")).PrivacyPage }),
  },
  {
    path: "terms",
    lazy: async () => ({ Component: (await import("./TermsPage")).TermsPage }),
  },
];
