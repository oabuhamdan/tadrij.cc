/**
 * The auth feature's addresses: `/sign-up` and `/sign-in`, one tab each of the same page. Pages
 * load lazily, so the route list stays importable without a browser (route-collision test).
 */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "sign-up",
    lazy: async () => {
      const { AuthPage } = await import("./AuthPage");
      return { Component: () => <AuthPage tab="signUp" /> };
    },
  },
  {
    path: "sign-in",
    lazy: async () => {
      const { AuthPage } = await import("./AuthPage");
      return { Component: () => <AuthPage tab="signIn" /> };
    },
  },
];
