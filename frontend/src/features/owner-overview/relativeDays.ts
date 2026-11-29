/** The "last activity" label of the students table (O02): today, yesterday or N days ago, from the API's whole days idle. */

export type RelativeDays = { kind: "today" } | { kind: "yesterday" } | { kind: "days"; count: number } | { kind: "never" };

/** `daysInactive` is the API's count of Amman calendar days since the last finished level; null when nothing was finished. */
export function relativeDays(daysInactive: number | null): RelativeDays {
  if (daysInactive === null) return { kind: "never" };
  if (daysInactive <= 0) return { kind: "today" };
  if (daysInactive === 1) return { kind: "yesterday" };
  return { kind: "days", count: daysInactive };
}
