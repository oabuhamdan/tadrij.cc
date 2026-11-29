/** The message key of a failed level write: the backend's 409 codes each have their own clear text. */
import { ApiError } from "../../api/ApiError";

const CODES = new Set([
  "level_order",
  "level_has_progress",
  "level_has_contributions",
  "level_not_found",
  "no_levels",
  "topic_not_found",
]);

export function levelErrorKey(error: unknown): string {
  const code = error instanceof ApiError && CODES.has(error.code) ? error.code : "generic";
  return `level.errors.${code}`;
}
