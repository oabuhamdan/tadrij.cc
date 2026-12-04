/** The message key of a failed topic write: the backend's 409 and 422 codes each have their own clear text. */
import { ApiError } from "../../api/ApiError";

const CODES = new Set([
  "topic_has_followers",
  "topic_has_progress",
  "topic_has_contributions",
  "step_full",
  "would_cycle",
  "parent_must_be_topic",
  "needs_parent",
  "too_many_topics",
  "topic_not_found",
  "from_depth_topics_only",
]);

export function topicErrorKey(error: unknown): string {
  const code = error instanceof ApiError && CODES.has(error.code) ? error.code : "generic";
  return `topic.errors.${code}`;
}
