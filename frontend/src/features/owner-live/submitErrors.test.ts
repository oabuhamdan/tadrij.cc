import { describe, expect, it } from "vitest";
import { ApiError } from "../../api/ApiError";
import { submitErrors } from "./submitErrors";

describe("submitErrors", () => {
  it("puts each custom code on its field", () => {
    expect(
      submitErrors(
        new ApiError(422, "starts_in_past", "", { date: "starts_in_past" }),
      ).fields,
    ).toEqual({ date: "owner-live:errors.starts_in_past" });
    expect(
      submitErrors(new ApiError(422, "join_url_host_mismatch", "")).fields,
    ).toEqual({ joinUrl: "owner-live:errors.join_url_host_mismatch" });
    expect(
      submitErrors(new ApiError(422, "level_not_available", "")).fields,
    ).toEqual({ option: "owner-live:errors.level_not_available" });
  });

  it("maps validation reasons to field messages and hides unknown reasons", () => {
    const error = new ApiError(422, "validation_error", "", {
      title: "too_long",
      join_url: "weird_reason",
    });
    expect(submitErrors(error).fields).toEqual({
      title: "app:fieldErrors.too_long",
      joinUrl: "app:fieldErrors.invalid",
    });
  });

  it("keeps a code without a field as a general message and never shows a raw code", () => {
    expect(submitErrors(new ApiError(409, "session_ended", "")).general).toBe(
      "owner-live:errors.session_ended",
    );
    expect(submitErrors(new ApiError(500, "something_new", "")).general).toBe(
      "app:errors.internal_error",
    );
    expect(submitErrors(new Error("x")).general).toBe(
      "app:errors.internal_error",
    );
  });
});
