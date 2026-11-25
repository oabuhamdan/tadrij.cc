/** The onboarding address `/onboarding` (ONBOARDING_PATH, where sign-up lands); the page loads lazily. */
import type { RouteObject } from "react-router";

export const routes: RouteObject[] = [
  {
    path: "onboarding",
    lazy: async () => ({
      Component: (await import("./OnboardingPage")).OnboardingPage,
    }),
  },
];
