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

export type ReviewDecision = components["schemas"]["DecisionIn"]["decision"];

/** The answers that need the owner's reason (the author reads it), as the API's `note_required`. */
export const NOTE_REQUIRED: readonly ReviewDecision[] = ["request_changes", "decline"];

/** The longest note the API takes. */
export const NOTE_MAX = 500;

/** The note field's id, so the keys and the required message can move focus to it. */
export const NOTE_ID = "review-note";

/** Puts the cursor in the note field. */
export function focusNote(): void {
  document.getElementById(NOTE_ID)?.focus();
}
