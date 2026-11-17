import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { I18nextProvider } from "react-i18next";
import { RouterProvider } from "react-router/dom";
import { createQueryClient } from "../api/queryClient";
import { ClockProvider } from "../clock";
import { i18n } from "../i18n/i18n";
import { LoadingState } from "./LoadingState";
import { createAppRouter } from "./router";

/** The root: query client, strings, the app clock, then the routes. */
export function App() {
  const [queryClient] = useState(createQueryClient);
  const [router] = useState(createAppRouter);
  return (
    <QueryClientProvider client={queryClient}>
      <I18nextProvider i18n={i18n}>
        <ClockProvider fallback={<LoadingState />}>
          <RouterProvider router={router} />
        </ClockProvider>
      </I18nextProvider>
    </QueryClientProvider>
  );
}
