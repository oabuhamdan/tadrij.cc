/** The pure rules of the Edit roles dialog: which stored roles are chosen and when Save is allowed. */
import type { AdminUser } from "./useAdminUsers";

/** The two roles an admin can grant here; `student` is everyone and `owner` is set on each path. */
export interface RoleChoice {
  trainer: boolean;
  admin: boolean;
}

/** The choice an account starts from, read off its role labels. */
export function choiceOf(roles: AdminUser["roles"]): RoleChoice {
  return { trainer: roles.includes("trainer"), admin: roles.includes("admin") };
}

/** True when `after` differs from `before` in either role. */
export function changed(before: RoleChoice, after: RoleChoice): boolean {
  return before.trainer !== after.trainer || before.admin !== after.admin;
}

/** Save needs a real change and no request already in flight. */
export function canSave(
  before: RoleChoice,
  after: RoleChoice,
  pending: boolean,
): boolean {
  return changed(before, after) && !pending;
}
