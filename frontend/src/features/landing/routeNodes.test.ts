import { describe, expect, it } from "vitest";
import { routeNodes } from "./routeNodes";

const topic = (slug: string) => ({ slug, short_title: { en: slug.toUpperCase(), ar: slug } });

describe("routeNodes", () => {
  it("numbers single-topic steps as stops and closes with the goal", () => {
    const nodes = routeNodes({ steps: [{ topics: [topic("a")] }, { topics: [topic("b")] }] });
    expect(nodes.map((n) => n.kind)).toEqual(["stop", "stop", "goal"]);
    expect(nodes[1]).toMatchObject({ number: 2, step: 2 });
  });

  it("makes a fork of a multi-topic step without consuming a stop number", () => {
    const nodes = routeNodes({
      steps: [{ topics: [topic("a")] }, { topics: [topic("r"), topic("n")] }, { topics: [topic("c")] }],
    });
    expect(nodes.map((n) => n.kind)).toEqual(["stop", "fork", "stop", "goal"]);
    expect(nodes[1]).toMatchObject({ step: 2, alternatives: [{ en: "R" }, { en: "N" }] });
    expect(nodes[2]).toMatchObject({ number: 2, step: 3 });
  });

  it("is just the goal for an empty path", () => {
    expect(routeNodes({ steps: [] }).map((n) => n.kind)).toEqual(["goal"]);
  });
});
