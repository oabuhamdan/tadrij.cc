/** Messages for a failed resource write: the server's field reasons map to texts on their fields; refusals that belong to the whole write have their own text. */
import { ApiError } from "../../api/ApiError";

const WRITE_CODES = new Set([
  "level_not_offered",
  "too_many_resources",
  "resource_not_found",
  "topic_not_found",
  "level_not_found",
]);

/** The message key of a refused write that is not about one field. */
export function resourceErrorKey(error: unknown): string {
  const code = error instanceof ApiError && WRITE_CODES.has(error.code) ? error.code : "generic";
  return `resource.errors.${code}`;
}
