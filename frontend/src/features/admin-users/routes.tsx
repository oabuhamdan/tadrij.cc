/** The admin users routes; each page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "admin",
    lazy: async () => ({
      Component: (await import("./OverviewPage")).OverviewPage,
    }),
  },
  {
    path: "admin/users",
    lazy: async () => ({
      Component: (await import("./UsersPage")).UsersPage,
    }),
  },
  {
    path: "invite/:token",
    lazy: async () => ({
      Component: (await import("./AcceptInvitationPage")).AcceptInvitationPage,
    }),
  },
];
