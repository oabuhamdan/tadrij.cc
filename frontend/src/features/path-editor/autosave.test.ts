import { describe, expect, it } from "vitest";
import {
  autosaveReducer,
  type AutosaveEvent,
  type AutosaveState,
} from "./autosave";

function play(
  events: AutosaveEvent[],
  from: AutosaveState = "idle",
): AutosaveState {
  return events.reduce(autosaveReducer, from);
}

describe("autosaveReducer", () => {
  it("waits after a valid edit, saves, then reports saved", () => {
    expect(play([{ type: "edit", valid: true }])).toBe("pending");
    expect(play([{ type: "edit", valid: true }, { type: "start" }])).toBe(
      "saving",
    );
    expect(
      play([
        { type: "edit", valid: true },
        { type: "start" },
        { type: "success" },
      ]),
    ).toBe("saved");
  });

  it("blocks an invalid edit and sends nothing", () => {
    expect(play([{ type: "edit", valid: false }])).toBe("blocked");
  });

  it("reports a failed save", () => {
    expect(
      play([
        { type: "edit", valid: true },
        { type: "start" },
        { type: "failure" },
      ]),
    ).toBe("failed");
  });

  it("keeps a newer edit visible when an older save finishes", () => {
    const edited = [
      { type: "edit", valid: true },
      { type: "start" },
      { type: "edit", valid: true },
    ] as const;
    expect(play([...edited, { type: "success" }])).toBe("pending");
    expect(play([...edited, { type: "failure" }])).toBe("pending");
    expect(
      play([
        { type: "edit", valid: true },
        { type: "start" },
        { type: "edit", valid: false },
        { type: "success" },
      ]),
    ).toBe("blocked");
  });
});
