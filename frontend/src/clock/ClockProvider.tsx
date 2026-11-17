import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { api, ok } from "../api/client";
import { BROWSER_CLOCK, browserNow, clockFromServer } from "./clockSource";
import { ClockContext } from "./context";

/**
 * Reads `GET /api/time` once and gives the app its clock. Until the API answers it renders
 * `fallback` (a loading state); if the API fails it uses the browser clock, silently, so an
 * offline dev page still renders.
 */
export function ClockProvider({ children, fallback }: { children: ReactNode; fallback: ReactNode }) {
  const time = useQuery({
    queryKey: ["clock"],
    queryFn: async () => clockFromServer(await ok(api.GET("/api/time")), browserNow()),
    retry: false,
    staleTime: Infinity,
    gcTime: Infinity,
  });
  if (time.isPending) return fallback;
  return <ClockContext value={time.data ?? BROWSER_CLOCK}>{children}</ClockContext>;
}
