import i18next from "i18next";
import { beforeAll, describe, expect, it } from "vitest";
import ar from "./strings.ar.json";
import en from "./strings.en.json";
import { courseHours, formatCourseSize } from "./courseSize";

beforeAll(async () => {
  await i18next.init({
    lng: "en",
    defaultNS: "courses",
    resources: { en: { courses: en }, ar: { courses: ar } },
    interpolation: { escapeValue: false },
  });
});

describe("courseHours", () => {
  it("keeps one decimal and trims .0", () => {
    expect(courseHours(150)).toBe("2.5");
    expect(courseHours(360)).toBe("6");
    expect(courseHours(284)).toBe("4.7");
  });
});

describe("formatCourseSize", () => {
  it("writes English plurals", () => {
    const t = i18next.getFixedT("en");
    expect(formatCourseSize(t, 12, 360)).toBe("12 lessons · 6 h");
    expect(formatCourseSize(t, 1, 90)).toBe("1 lesson · 1.5 h");
  });

  it("writes Arabic plurals with Latin digits", () => {
    const t = i18next.getFixedT("ar");
    expect(formatCourseSize(t, 12, 284)).toBe("12 درساً · 4.7 س");
    expect(formatCourseSize(t, 6, 150)).toBe("6 دروس · 2.5 س");
    expect(formatCourseSize(t, 2, 60)).toBe("درسان · 1 س");
  });
});
