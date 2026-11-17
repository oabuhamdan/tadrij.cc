import { createContext } from "react";
import { BROWSER_CLOCK, type ClockSource } from "./clockSource";

/** The clock source the provider read from the API (browser clock outside a provider). */
export const ClockContext = createContext<ClockSource>(BROWSER_CLOCK);
