/** Mounts the analytics tag for the whole app (renders nothing); see `useAnalyticsTag`. */
import { useAnalyticsTag } from "./useAnalytics";

export function AnalyticsTag(): null {
  useAnalyticsTag();
  return null;
}
