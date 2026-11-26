import { describe, expect, it } from "vitest";
import { firstName, greetingPart, hourInZone } from "./greeting";
import { toDate } from "../../clock/clockSource";

describe("greetingPart", () => {
  it.each([
    [0, "morning"],
    [11, "morning"],
    [12, "evening"],
    [23, "evening"],
  ] as const)("hour %i is %s", (hour, part) => {
    expect(greetingPart(hour)).toBe(part);
  });
});

describe("hourInZone", () => {
  it("reads the hour in the zone, midnight as 0", () => {
    expect(hourInZone(toDate(Date.parse("2026-10-20T14:00:00Z")), "Asia/Amman")).toBe(17);
    expect(hourInZone(toDate(Date.parse("2026-10-20T21:00:00Z")), "Asia/Amman")).toBe(0);
  });
});

describe("firstName", () => {
  it("takes the first word", () => {
    expect(firstName("Muna Omari")).toBe("Muna");
    expect(firstName("  منى العمري ")).toBe("منى");
    expect(firstName("Muna")).toBe("Muna");
  });
});
