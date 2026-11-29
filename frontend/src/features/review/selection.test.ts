import { describe, expect, it } from "vitest";
import type { ReviewItem } from "./reviewTypes";
import { dayProgress, moveSelection, openItem } from "./selection";

const items = [{ id: 1 }, { id: 2 }, { id: 3 }] as ReviewItem[];

describe("openItem", () => {
  it("opens the asked one, else the first, else nothing", () => {
    expect(openItem(items, "2")?.id).toBe(2);
    expect(openItem(items, "9")?.id).toBe(1);
    expect(openItem(items, null)?.id).toBe(1);
    expect(openItem([], "2")).toBeNull();
  });
});

describe("moveSelection", () => {
  it("moves one place and stops at both ends", () => {
    expect(moveSelection(items, items[0] ?? null, 1)?.id).toBe(2);
    expect(moveSelection(items, items[2] ?? null, 1)?.id).toBe(3);
    expect(moveSelection(items, items[0] ?? null, -1)?.id).toBe(1);
    expect(moveSelection([], null, 1)).toBeNull();
  });
});

describe("dayProgress", () => {
  it("is decided today over decided today plus waiting", () => {
    expect(dayProgress(2, 3)).toEqual({ done: 2, total: 5 });
  });
});
