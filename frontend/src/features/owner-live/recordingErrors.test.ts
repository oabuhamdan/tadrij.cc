import { describe, expect, it } from "vitest";
import { ApiError } from "../../api/ApiError";
import { recordingErrorKey } from "./recordingErrors";

describe("recordingErrorKey", () => {
  it("puts an invalid link and an unfinished session on the field", () => {
    expect(
      recordingErrorKey(
        new ApiError(422, "invalid_url", "x", { recording_url: "invalid_url" }),
      ),
    ).toBe("owner-live:recording.errors.invalid_url");
    expect(recordingErrorKey(new ApiError(409, "session_not_ended", "x"))).toBe(
      "owner-live:recording.errors.session_not_ended",
    );
  });

  it("reads anything else as the generic error", () => {
    expect(recordingErrorKey(new ApiError(500, "weird", "x"))).toBe(
      "app:errors.internal_error",
    );
  });
});
