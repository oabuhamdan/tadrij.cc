/** The review queue's API shapes, named once for the feature. */
import type { components } from "../../api/schema";

export type ReviewItem = components["schemas"]["ReviewItem"];
export type QueueTab = "waiting" | "snoozed" | "done";

/** The tabs in screen order; they are the API's `tab` values. */
export const QUEUE_TABS: readonly QueueTab[] = ["waiting", "snoozed", "done"];

/** The tab named by `?tab=`; anything else is Waiting. */
export function parseQueueTab(value: string | null): QueueTab {
  return QUEUE_TABS.find((tab) => tab === value) ?? "waiting";
}
