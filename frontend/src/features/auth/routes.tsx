/**
 * The auth feature's addresses: `/sign-up` (feature 1); `/sign-in` joins in feature 2. Pages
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
];
