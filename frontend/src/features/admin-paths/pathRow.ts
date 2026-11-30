/** What a path card says and offers, decided from the row alone (design A03: three action labels, red late review). */
import type { AdminPath } from "./useAdminPaths";

/** Which settings field the card's action opens on. */
export type PathAction = "assign" | "review" | "change";

/** design note A03: no owner -> "Assign owner"; a late review -> "Set review date"; otherwise "Change owner". */
export function actionFor(row: Pick<AdminPath, "owner" | "review_overdue">): PathAction {
  if (row.owner === null) return "assign";
  if (row.review_overdue) return "review";
  return "change";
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
