/** The owner dialog's form as plain logic: starting values, the fields that changed, and the checks the server also makes. */
import type { PathChanges } from "./useUpdatePath";
import type { AdminPath } from "./useAdminPaths";

export interface OwnerValues {
  owner: string;
  backup: string;
}

export type OwnerField = keyof OwnerValues;

/** A field's problem, as a key under `owner.problem.*`. */
export type OwnerProblems = Partial<Record<OwnerField, string>>;

/** The trainer slugs the row has now. */
export function ownerValuesOf(row: Pick<AdminPath, "owner" | "backup_owner">): OwnerValues {
  return { owner: row.owner?.slug ?? "", backup: row.backup_owner?.slug ?? "" };
}

/** Checks the browser can make before sending; the server repeats them. */
export function ownerProblemsOf(values: OwnerValues): OwnerProblems {
  if (values.backup === "") return {};
  if (values.owner === "") return { backup: "backupWithoutOwner" };
  if (values.backup === values.owner) return { backup: "backupSameAsOwner" };
  return {};
}

/** Only the trainers that differ from the row, as the PATCH body (empty when nothing changed). */
export function ownerChangesOf(row: Pick<AdminPath, "owner" | "backup_owner">, values: OwnerValues): PathChanges {
  const before = ownerValuesOf(row);
  const changes: PathChanges = {};
  if (values.owner !== before.owner) changes.owner = values.owner === "" ? null : values.owner;
  if (values.backup !== before.backup) changes.backup_owner = values.backup === "" ? null : values.backup;
  return changes;
}
