/**
 * The design preview routes, present only when the build sets `VITE_DESIGN_PREVIEW=1` (dev and
 * e2e). Vite replaces the flag at build time, so a production build drops this branch and never
 * emits the preview chunks.
 */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] =
  import.meta.env.VITE_DESIGN_PREVIEW === "1"
    ? [
        {
          path: "design-system",
          lazy: async () => ({ Component: (await import("./DesignPreviewPage")).DesignPreviewPage }),
        },
        {
          path: "design-system/site/:section",
          lazy: async () => ({ Component: (await import("./SitePreviewPage")).SitePreviewPage }),
        },
        {
          path: "design-system/panel/:panel",
          lazy: async () => ({ Component: (await import("./PanelPreviewPage")).PanelPreviewPage }),
        },
        {
          path: "design-system/crash",
          lazy: async () => ({ Component: (await import("./CrashPage")).CrashPage }),
        },
      ]
    : [];
