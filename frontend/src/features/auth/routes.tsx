/**
 * The auth feature's addresses: `/sign-up` and `/sign-in`, one tab each of the same page, and the
 * account-email pages (`/verify-email`, `/forgot-password`, `/reset-password`). Pages load
 * lazily, so the route list stays importable without a browser (route-collision test).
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
  {
    path: "verify-email",
    lazy: async () => ({ Component: (await import("./VerifyEmailPage")).VerifyEmailPage }),
  },
  {
    path: "forgot-password",
    lazy: async () => ({ Component: (await import("./ForgotPasswordPage")).ForgotPasswordPage }),
  },
  {
    path: "reset-password",
    lazy: async () => ({ Component: (await import("./ResetPasswordPage")).ResetPasswordPage }),
  },
];
