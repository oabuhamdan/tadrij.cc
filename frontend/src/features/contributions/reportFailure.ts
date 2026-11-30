/** Which message a failed report shows: already sent by this person, too many reports in a minute, the contribution is gone, or anything else. */
import { ApiError } from "../../api/ApiError";

export type ReportFailure = "alreadyReported" | "rateLimited" | "gone" | "invalid" | "generic";

export function reportFailure(error: unknown): ReportFailure {
  if (!(error instanceof ApiError)) return "generic";
  if (error.code === "already_reported") return "alreadyReported";
  if (error.code === "contribution_not_found") return "gone";
  if (error.status === 429) return "rateLimited";
  if (error.status === 422) return "invalid";
  return "generic";
}
