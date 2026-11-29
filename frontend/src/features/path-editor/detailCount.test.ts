import { describe, expect, it } from "vitest";
import { detailCount, type DetailInput } from "./detailCount";

const empty: DetailInput = {
  about: { ar: "", en: "" },
  doneWhen: { ar: "", en: "" },
  tip: { ar: "", en: "" },
  stepsAr: "",
  stepsEn: "",
  url: "",
  isProject: false,
  linkUrls: [],
};

describe("detailCount", () => {
  it("is 0 for an empty resource", () => {
    expect(detailCount(empty)).toBe(0);
  });

  it("counts a text only when both languages are filled", () => {
    expect(detailCount({ ...empty, about: { ar: "نص", en: "" } })).toBe(0);
    expect(detailCount({ ...empty, about: { ar: "نص", en: "text" } })).toBe(1);
  });

  it("counts a step in either language, ignoring blank lines", () => {
    expect(detailCount({ ...empty, stepsEn: "\n 1. Watch" })).toBe(1);
    expect(detailCount({ ...empty, stepsAr: "  \n" })).toBe(0);
  });

  it("counts the main link or an extra link once", () => {
    expect(detailCount({ ...empty, url: "https://a.example" })).toBe(1);
    expect(detailCount({ ...empty, url: "https://a.example", linkUrls: ["https://b.example"] })).toBe(1);
    expect(detailCount({ ...empty, linkUrls: ["https://b.example"] })).toBe(1);
  });

  it("ignores the main link of a project", () => {
    expect(detailCount({ ...empty, isProject: true, url: "https://a.example" })).toBe(0);
  });

  it("is 5 when everything is filled", () => {
    const full: DetailInput = {
      about: { ar: "a", en: "a" },
      doneWhen: { ar: "a", en: "a" },
      tip: { ar: "a", en: "a" },
      stepsAr: "a",
      stepsEn: "a",
      url: "https://a.example",
      isProject: false,
      linkUrls: [],
    };
    expect(detailCount(full)).toBe(5);
  });
});
