import { describe, expect, it } from "vitest";
import type { MapNodeData } from "../roadmap-map/mapTypes";
import { studentMaps } from "./studentMaps";
import type { ProgressData } from "./types";

const node = (slug: string, kind: "topic" | "fork" | "milestone"): MapNodeData =>
  ({ slug, kind, comes_after: [] }) as unknown as MapNodeData;

const progress = {
  nodes: [
    { slug: "html", state: "done", completed_depths: ["essentials", "practitioner"], counted: true, hidden: false },
    { slug: "git", state: "available", completed_depths: [], counted: true, hidden: false },
    { slug: "fork", state: "done", completed_depths: [], counted: false, hidden: false },
  ],
} as unknown as ProgressData;

describe("studentMaps", () => {
  it("maps server states, draws forks as forks and keeps completed depths", () => {
    const maps = studentMaps(
      [node("html", "topic"), node("git", "topic"), node("fork", "fork"), node("ghost", "topic")],
      progress,
    );
    expect(Object.fromEntries(maps.states)).toEqual({
      html: "done",
      git: "available",
      fork: "forkDone",
      ghost: "locked",
    });
    expect(maps.completedDepths.get("html")).toEqual(["essentials", "practitioner"]);
  });
});
