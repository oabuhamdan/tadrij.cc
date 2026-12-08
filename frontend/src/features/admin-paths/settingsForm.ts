/** The settings dialog's form as plain logic: starting values, the fields that changed, and the checks the server also makes. */
import { coverProblem } from "./createForm";
import type { SettingsFocus } from "./pathRow";
import type { PathChanges } from "./useUpdatePath";
import type { AdminPath, PathStatus } from "./useAdminPaths";

export const HOURS_MAX = 2000;
const FIRST_REVIEW_DATE = "2020-01-01";

export interface SettingsValues {
  /** The slug of the chosen field. */
  field: string;
  /** The cover image link; empty means the neutral placeholder. */
  cover: string;
  status: PathStatus;
  audience: string;
  essentials: string;
  practitioner: string;
  mastery: string;
  reviewedOn: string;
}

export type SettingsField = "field" | "cover" | "audience" | "hours" | "reviewedOn";

/** A field's problem, as a key under `settings.problem.*`. */
export type SettingsProblems = Partial<Record<SettingsField, string>>;

const text = (value: number | undefined): string => (value === undefined ? "" : String(value));

/** design note A03: "Set review date" starts the date at today, so saving records the review; other actions start from the stored date. */
export function valuesOf(row: AdminPath, focus: SettingsFocus, today: string): SettingsValues {
  return {
    field: row.field.slug,
    cover: row.cover_url ?? "",
    status: row.status,
    audience: row.audience ?? "",
    essentials: text(row.hours?.essentials),
    practitioner: text(row.hours?.practitioner),
    mastery: text(row.hours?.mastery),
    reviewedOn: focus === "review" ? today : (row.last_reviewed_on ?? ""),
  };
}

const wholeNumber = (value: string): number | null => (/^\d{1,5}$/.test(value.trim()) ? Number(value.trim()) : null);

/** The three hours as numbers when all are whole, else null. */
function hoursOf(values: SettingsValues): { essentials: number; practitioner: number; mastery: number } | null {
  const essentials = wholeNumber(values.essentials);
  const practitioner = wholeNumber(values.practitioner);
  const mastery = wholeNumber(values.mastery);
  if (essentials === null || practitioner === null || mastery === null) return null;
  return { essentials, practitioner, mastery };
}

const hoursBlank = (values: SettingsValues): boolean => [values.essentials, values.practitioner, values.mastery].every((v) => v.trim() === "");

/** Checks the browser can make before sending; the server repeats them. */
export function problemsOf(row: AdminPath, values: SettingsValues, today: string): SettingsProblems {
  const problems: SettingsProblems = {};
  if (values.field === "") problems.field = "missing";
  const cover = coverProblem(values.cover);
  if (cover) problems.cover = cover;
  const hours = hoursOf(values);
  const keepsNoHours = row.hours === null && hoursBlank(values);
  if (!keepsNoHours) {
    const inRange = hours !== null && hours.essentials >= 1 && hours.mastery <= HOURS_MAX;
    const ordered = hours !== null && hours.essentials <= hours.practitioner && hours.practitioner <= hours.mastery;
    if (!inRange || !ordered) problems.hours = "hours";
  }
  if (values.reviewedOn > today) problems.reviewedOn = "reviewFuture";
  else if (values.reviewedOn !== "" && values.reviewedOn < FIRST_REVIEW_DATE) problems.reviewedOn = "reviewOld";
  return problems;
}

/** Only the fields that differ from the row, as the PATCH body (empty when nothing changed). */
export function changesOf(row: AdminPath, values: SettingsValues): PathChanges {
  const changes: PathChanges = {};
  if (values.field !== row.field.slug) changes.field = values.field;
  if (values.cover.trim() !== (row.cover_url ?? "")) changes.cover_url = values.cover.trim() === "" ? null : values.cover.trim();
  if (values.status !== row.status) changes.status = values.status;
  if (values.audience !== "" && values.audience !== (row.audience ?? "")) {
    changes.audience = values.audience as NonNullable<AdminPath["audience"]>;
  }
  const before = valuesOf(row, "status", "");
  const hoursChanged = (["essentials", "practitioner", "mastery"] as const).some((key) => values[key].trim() !== before[key]);
  const hours = hoursOf(values);
  if (hoursChanged && hours !== null) changes.hours = hours;
  if (values.reviewedOn !== "" && values.reviewedOn !== (row.last_reviewed_on ?? "")) changes.reviewed_on = values.reviewedOn;
  return changes;
}

/** True when a live path is being moved off live: the dialog asks the admin to confirm first. */
export function takesDown(row: AdminPath, values: SettingsValues): boolean {
  return row.status === "live" && values.status !== "live";
}

/** What a live path would still lack: the row's `go_live.missing`, minus audience or hours the form now fills in (the server decides on save). */
export function missingForLive(row: AdminPath, values: SettingsValues): ("owner" | "audience" | "hours")[] {
  return row.go_live.missing.filter((item) => {
    if (item === "audience") return values.audience === "";
    if (item === "hours") return hoursOf(values) === null;
    return true;
  });
}
