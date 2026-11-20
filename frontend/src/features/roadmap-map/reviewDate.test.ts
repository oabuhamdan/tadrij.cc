import { expect, it } from "vitest";
import { formatReviewDate } from "./reviewDate";

it("prints the date without shifting it, in both languages", () => {
  expect(formatReviewDate("2026-09-28", "en")).toBe("September 28, 2026");
  expect(formatReviewDate("2026-09-28", "ar")).toBe("28 سبتمبر 2026");
});

it("returns null for anything that is not a date", () => {
  expect(formatReviewDate("28/09/2026", "en")).toBeNull();
});
