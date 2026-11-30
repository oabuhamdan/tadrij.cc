import { describe, expect, it } from "vitest";
import { fieldsOfGoals, goalsOfField, isOfferedGoal, type GoalPath } from "./goalFilter";

const goal = (slug: string, field: string, status: GoalPath["status"] = "live"): GoalPath => ({
  slug,
  status,
  title: { ar: slug, en: slug },
  field: { slug: field, name: { ar: field, en: field } },
});
const GOALS = [goal("web", "software"), goal("data", "data"), goal("mobile", "software", "coming_soon")];

describe("goal filtering", () => {
  it("lists each field once, in first-seen order", () => {
    expect(fieldsOfGoals(GOALS).map((field) => field.slug)).toEqual(["software", "data"]);
    expect(fieldsOfGoals([])).toEqual([]);
  });
  it("keeps the goals of the chosen field, or all of them", () => {
    expect(goalsOfField(GOALS, "software").map((item) => item.slug)).toEqual(["web", "mobile"]);
    expect(goalsOfField(GOALS, undefined)).toHaveLength(3);
    expect(goalsOfField(GOALS, "other")).toEqual([]);
  });
  it("knows which slugs are offered", () => {
    expect(isOfferedGoal(GOALS, "data")).toBe(true);
    expect(isOfferedGoal(GOALS, "hidden-draft")).toBe(false);
  });
});
