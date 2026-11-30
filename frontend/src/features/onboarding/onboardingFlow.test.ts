import { describe, expect, it } from "vitest";
import {
  effectiveDepth,
  flowReducer,
  goalForSave,
  initialFlow,
  NOT_SURE,
  stepNumber,
} from "./onboardingFlow";

describe("onboarding flow", () => {
  it("does not leave a question without an answer", () => {
    expect(flowReducer(initialFlow(), { type: "next" }).step).toBe("goal");
    const picked = flowReducer(initialFlow(), {
      type: "pick",
      answers: { goal: "web-development" },
    });
    expect(flowReducer(picked, { type: "next" }).step).toBe("experience");
  });

  it("keeps the answers when going back", () => {
    let state = flowReducer(initialFlow(), {
      type: "pick",
      answers: { goal: "data-analysis", experience: "some" },
    });
    state = flowReducer(flowReducer(state, { type: "next" }), { type: "next" });
    expect(state.step).toBe("depth");
    state = flowReducer(flowReducer(state, { type: "back" }), { type: "back" });
    expect(state.step).toBe("goal");
    expect(state.answers).toMatchObject({ goal: "data-analysis", experience: "some" });
  });

  it("finishing shows the suggestion, back returns to depth, and skipping defaults to Essentials", () => {
    const state = flowReducer(initialFlow(), { type: "finish" });
    expect(state.step).toBe("suggestion");
    expect(effectiveDepth(state.answers)).toBe("essentials");
    expect(flowReducer(state, { type: "back" }).step).toBe("depth");
    expect(
      effectiveDepth({ goal: null, experience: null, depth: "mastery" }),
    ).toBe("mastery");
  });

  it("saves Not sure yet as no goal and keeps a path slug", () => {
    expect(goalForSave(NOT_SURE)).toBeNull();
    expect(goalForSave(null)).toBeNull();
    expect(goalForSave("hvac-basics")).toBe("hvac-basics");
    const picked = flowReducer(initialFlow(), { type: "pick", answers: { goal: NOT_SURE } });
    expect(flowReducer(picked, { type: "next" }).step).toBe("experience");
  });

  it("numbers only the questions", () => {
    expect(stepNumber("depth")).toBe(3);
    expect(stepNumber("suggestion")).toBeNull();
  });
});
