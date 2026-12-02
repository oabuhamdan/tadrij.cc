/**
 * Analytics hooks. `useAnalyticsTag` runs once at the app root, so every document (public, panel,
 * sign-up, onboarding) has the tag ready for key events: it does nothing while `GET /api/site` has
 * no `ga_measurement_id`; otherwise it states consent as denied and follows the visitor's choice
 * (Consent Mode basic: Google's script loads only after Accept, never after Decline).
 * `usePageViews` runs in `SiteLayout` and sends `page_view` on each public address once granted.
 */
import { useEffect } from "react";
import { useLocation } from "react-router";
import { useNow } from "../../clock";
import { useLanguage } from "../../i18n/useLanguage";
import { useSiteQuery } from "../seo/useBrand";
import { useConsent } from "./useConsent";
import { pageViewAddress } from "./pageView";
import { defineTag, loadTagScript, sendPageView, updateTagConsent } from "./tag";

/** The tag only needs its start time, so the clock refreshes hourly here instead of every second. */
const START_TIME_REFRESH_MS = 3_600_000;

/** The address of the last page view sent, so a re-render or a remount never counts twice. */
let lastSent: string | null = null;

/** Defines the tag and follows the consent choice on any document. */
export function useAnalyticsTag(): void {
  const id = useSiteQuery().data?.ga_measurement_id ?? "";
  const { choice } = useConsent();
  const startedAt = useNow(START_TIME_REFRESH_MS);

  useEffect(() => {
    if (id !== "") defineTag(id, startedAt);
  }, [id, startedAt]);

  useEffect(() => {
    if (id === "" || choice === null) return;
    updateTagConsent(choice);
    if (choice === "granted") loadTagScript();
  }, [id, choice]);
}

/** Sends one page view per public address once consent is granted. */
export function usePageViews(): void {
  const id = useSiteQuery().data?.ga_measurement_id ?? "";
  const { choice } = useConsent();
  const { pathname, search } = useLocation();
  const { lang } = useLanguage();

  useEffect(() => {
    if (id === "" || choice !== "granted") {
      lastSent = null;
      return;
    }
    const address = pageViewAddress(pathname, search, lang);
    if (address === null || address === lastSent) return;
    lastSent = address;
    sendPageView(address);
  }, [id, choice, pathname, search, lang]);
}
