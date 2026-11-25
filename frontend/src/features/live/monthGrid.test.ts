import { describe, expect, it } from "vitest";
import {
  addMonths,
  daysInMonth,
  groupByDay,
  monthGrid,
  moveFocus,
  windowFor,
} from "./monthGrid";

const blanksBefore = (month: string) =>
  monthGrid(month).findIndex((cell) => cell !== null);

describe("monthGrid", () => {
  it("starts October 2026 (a Thursday) after five blanks and fills the last week", () => {
    const cells = monthGrid("2026-10");
    expect(blanksBefore("2026-10")).toBe(5);
    expect(cells.filter((c) => c).length).toBe(31);
    expect(cells.length).toBe(42);
    expect(cells[5]?.key).toBe("2026-10-01");
  });

  it("has no leading blanks when the month starts on a Saturday (August 2026)", () => {
    expect(blanksBefore("2026-08")).toBe(0);
    expect(monthGrid("2026-08").length).toBe(35);
  });

  it("has six leading blanks when the month starts on a Friday (May 2026) and six rows", () => {
    expect(blanksBefore("2026-05")).toBe(6);
    expect(monthGrid("2026-05").length).toBe(42);
  });

  it("counts leap-year February", () => {
    expect(daysInMonth("2028-02")).toBe(29);
    expect(daysInMonth("2026-02")).toBe(28);
  });

  it("moves across year boundaries", () => {
    expect(addMonths("2026-12", 1)).toBe("2027-01");
    expect(addMonths("2026-01", -1)).toBe("2025-12");
  });

  it("requests one day before and after the month in UTC", () => {
    expect(windowFor("2026-10")).toEqual({
      from: "2026-09-30T00:00:00Z",
      to: "2026-11-02T00:00:00Z",
    });
  });

  it("groups a session around midnight on different days in two zones", () => {
    const late = [{ starts_at: "2026-10-20T21:30:00Z" }];
    expect([...groupByDay(late, "Asia/Amman").keys()]).toEqual(["2026-10-21"]);
    expect([...groupByDay(late, "America/New_York").keys()]).toEqual([
      "2026-10-20",
    ]);
  });
});

describe("moveFocus", () => {
  it("moves a day with left and right and mirrors them in RTL", () => {
    expect(moveFocus(10, "ArrowRight", false, "2026-10")).toBe(11);
    expect(moveFocus(10, "ArrowLeft", false, "2026-10")).toBe(9);
    expect(moveFocus(10, "ArrowLeft", true, "2026-10")).toBe(11);
    expect(moveFocus(10, "ArrowRight", true, "2026-10")).toBe(9);
  });

  it("moves a week with up and down and stays inside the month", () => {
    expect(moveFocus(10, "ArrowDown", false, "2026-10")).toBe(17);
    expect(moveFocus(28, "ArrowDown", false, "2026-10")).toBe(31);
    expect(moveFocus(3, "ArrowUp", false, "2026-10")).toBe(1);
  });

  it("jumps to the start and end of the Saturday-first week", () => {
    // 22 Oct 2026 is a Thursday: its week runs Sat 17 to Fri 23.
    expect(moveFocus(22, "Home", false, "2026-10")).toBe(17);
    expect(moveFocus(22, "End", false, "2026-10")).toBe(23);
  });
});
