import { describe, expect, it } from "vitest";
import { defaultStop, healthShape, selectedStop } from "./healthShape";

const stop = (slug: string, state: "good" | "watch" | "bad" | "no_data") => ({ slug, state });

describe("healthShape", () => {
  it("gives each state its own shape", () => {
    expect(healthShape("good")).toBe("circle");
    expect(healthShape("watch")).toBe("square");
    expect(healthShape("bad")).toBe("diamond");
    expect(healthShape("no_data")).toBe("dashed");
  });
});

describe("selectedStop", () => {
  const stops = [stop("a", "good"), stop("b", "watch"), stop("c", "bad"), stop("d", "bad")];

  it("defaults to the first bad stop, then the first to watch, then the first", () => {
    expect(defaultStop(stops)?.slug).toBe("c");
    expect(defaultStop(stops.slice(0, 2))?.slug).toBe("b");
    expect(defaultStop([stop("a", "good"), stop("e", "no_data")])?.slug).toBe("a");
    expect(defaultStop([])).toBeUndefined();
  });

  it("takes the requested stop when it exists and ignores an unknown one", () => {
    expect(selectedStop(stops, "a")?.slug).toBe("a");
    expect(selectedStop(stops, "zzz")?.slug).toBe("c");
    expect(selectedStop(stops, null)?.slug).toBe("c");
  });
});
