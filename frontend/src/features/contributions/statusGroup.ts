/**
 * How a contribution's raw status shows on My contributions (spec feature 3): its chip, the
 * tab it belongs to, the timestamp its "when" line uses, and the default note of a duplicate.
 */
import type { components } from "../../api/schema";

export type MyContributionData = components["schemas"]["MyContribution"];

/** The tabs, in screen order; they are the API's `status` filter values. */
export const TABS = ["all", "in_review", "accepted", "changes_requested"] as const;
export type Tab = (typeof TABS)[number];

/** The tab named by `?status=`; anything else is All. */
export function parseTab(value: string | null): Tab {
  return TABS.find((tab) => tab === value) ?? "all";
}

/** The chip of a row: declined and duplicate rows read "Not accepted"; snoozed is still in review. */
export type Chip = "in_review" | "accepted" | "changes_requested" | "not_accepted";

export function chipOf(status: string): Chip {
  if (status === "accepted" || status === "changes_requested") return status;
  if (status === "declined" || status === "duplicate") return "not_accepted";
  return "in_review";
}

/** A duplicate without a reviewer note says so by default; every other row shows only its note. */
export function hasDefaultNote(status: string, note: string | null): boolean {
  return status === "duplicate" && !note;
}

/** What the "when" line says and from which timestamp. */
export type Stamp = { verb: "sent" | "resent" | "accepted" | "reviewed"; at: string };

export function stampOf(row: MyContributionData): Stamp {
  const chip = chipOf(row.status);
  if (chip === "in_review") {
    return row.resubmitted_at ? { verb: "resent", at: row.resubmitted_at } : { verb: "sent", at: row.submitted_at };
  }
  const at = row.decided_at ?? row.submitted_at;
  return { verb: chip === "accepted" ? "accepted" : "reviewed", at };
}
