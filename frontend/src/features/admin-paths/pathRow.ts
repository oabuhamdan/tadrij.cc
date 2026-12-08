/** What a path card says and offers, decided from the row alone (design A03: three action labels, red late review). */
import type { AdminPath } from "./useAdminPaths";

/** Which settings field the Settings dialog opens on; "review" also starts the date at today. */
export type SettingsFocus = "status" | "review" | "audience" | "hours";

/** design note A03: no owner -> "Assign owner", otherwise "Change owner"; either opens the owner dialog. */
export function ownerActionFor(row: Pick<AdminPath, "owner">): "assign" | "change" {
  return row.owner === null ? "assign" : "change";
}

/** design note A03: "Set review date" shows only while the review is overdue or has never been done. */
export function needsReviewDate(row: Pick<AdminPath, "last_reviewed_on" | "review_overdue">): boolean {
  return row.review_overdue || row.last_reviewed_on === null;
}

/** What the go-live checklist shows: nothing for a live path, the missing items for a draft or coming-soon one. */
export type ChecklistKind = "hidden" | "needs" | "ready";

/** design note ADR 0018: the checklist reads `go_live` from the row; the browser recomputes nothing. */
export function checklistKind(row: Pick<AdminPath, "status" | "go_live">): ChecklistKind {
  if (row.status === "live") return "hidden";
  return row.go_live.ready ? "ready" : "needs";
}

export type ReviewLabel =
  | { kind: "none" }
  | { kind: "never" }
  | { kind: "reviewed"; date: string; lateDays: number | null };

/** The last-review line: a dash for an unreviewed draft, "never reviewed" for a live path, the date with days late when overdue. */
export function reviewLabel(row: Pick<AdminPath, "last_reviewed_on" | "review_overdue" | "review_overdue_days">): ReviewLabel {
  if (row.last_reviewed_on === null) return row.review_overdue ? { kind: "never" } : { kind: "none" };
  return { kind: "reviewed", date: row.last_reviewed_on, lateDays: row.review_overdue ? row.review_overdue_days : null };
}
