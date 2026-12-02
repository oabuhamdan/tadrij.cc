/** The shared consent state as a React hook: every banner, footer button and tag effect reads one store. */
import { useSyncExternalStore } from "react";
import { consent, type ConsentState } from "./consent";

export function useConsent(): ConsentState {
  return useSyncExternalStore(consent.subscribe, consent.get);
}
