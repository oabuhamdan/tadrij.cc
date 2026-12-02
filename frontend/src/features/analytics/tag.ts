/**
 * The Google tag (ADR 0013). `defineTag` creates `dataLayer` and `gtag` and states Consent Mode v2
 * as denied for every storage type before anything is requested; `loadTagScript` requests Google's
 * script (called only after Accept); `trackEvent` sends one of three key events and does nothing
 * without consent. Event parameters are typed so no email, name or id can be passed.
 */
import { consent } from "./consent";

type Gtag = (...args: unknown[]) => void;

declare global {
  interface Window {
    dataLayer?: unknown[];
    gtag?: Gtag;
  }
}

/** The measurement ID shape the API guarantees (`GA_MEASUREMENT_ID`). */
const MEASUREMENT_ID = /^G-[A-Z0-9]{6,12}$/;
const TAG_URL = "https://www.googletagmanager.com/gtag/js";
const STORAGE_TYPES = ["ad_storage", "ad_user_data", "ad_personalization", "analytics_storage"] as const;

let configuredId: string | null = null;
let scriptRequested = false;

export type KeyEvent =
  | { name: "sign_up" }
  | { name: "start_path" }
  | { name: "share"; channel: string };

/** True for an ID of the expected shape; anything else keeps analytics off. */
export function isMeasurementId(value: string): boolean {
  return MEASUREMENT_ID.test(value);
}

/** Defines `gtag` with consent denied, then configures the property without automatic page views. Once. */
export function defineTag(id: string, startedAt: Date): void {
  if (configuredId !== null || !isMeasurementId(id)) return;
  configuredId = id;
  window.dataLayer = window.dataLayer ?? [];
  const layer = window.dataLayer;
  // gtag.js reads the `arguments` object itself, so a rest array would not be understood.
  window.gtag = function gtag() {
    // eslint-disable-next-line prefer-rest-params
    layer.push(arguments);
  };
  const denied = Object.fromEntries(STORAGE_TYPES.map((type) => [type, "denied"]));
  window.gtag("consent", "default", denied);
  window.gtag("js", startedAt);
  window.gtag("config", id, { send_page_view: false, allow_google_signals: false, allow_ad_personalization_signals: false });
}

/** Whether `defineTag` has run for a valid ID. */
export function tagIsDefined(): boolean {
  return configuredId !== null && window.gtag !== undefined;
}

/** Grants or withdraws analytics storage; advertising storage is never granted. */
export function updateTagConsent(choice: "granted" | "denied"): void {
  if (!tagIsDefined()) return;
  window.gtag?.("consent", "update", { analytics_storage: choice });
}

/** Requests Google's script once (only after the visitor accepted). */
export function loadTagScript(): void {
  if (configuredId === null || scriptRequested) return;
  scriptRequested = true;
  const script = document.createElement("script");
  script.async = true;
  script.src = `${TAG_URL}?id=${encodeURIComponent(configuredId)}`;
  document.head.appendChild(script);
}

/** Sends `page_view` for an address built by `pageViewAddress`; nothing without consent. */
export function sendPageView(address: string): void {
  if (!tagIsDefined() || consent.get().choice !== "granted") return;
  window.gtag?.("event", "page_view", {
    page_path: address,
    page_location: `${window.location.origin}${address}`,
  });
}

/** Sends a key event; nothing without consent or when analytics is off. */
export function trackEvent(event: KeyEvent): void {
  if (!tagIsDefined() || consent.get().choice !== "granted") return;
  const { name, ...params } = event;
  window.gtag?.("event", name, params);
}

/** Forgets the tag so a test can start clean. */
export function resetTagForTests(): void {
  configuredId = null;
  scriptRequested = false;
}
