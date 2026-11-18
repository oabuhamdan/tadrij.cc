import { afterEach, describe, expect, it, vi } from "vitest";
import { buildResources, discoveredStringFiles, stringsProblems } from "./resources";

const ERROR_CODES = [
  "not_found",
  "validation_error",
  "unauthenticated",
  "forbidden",
  "csrf_failed",
  "payload_too_large",
  "rate_limited",
  "service_unavailable",
  "internal_error",
  "network_error",
  "timeout",
];
const FIELD_REASONS = [
  "missing",
  "too_short",
  "too_long",
  "out_of_range",
  "invalid_choice",
  "invalid_format",
  "invalid_url",
  "invalid",
];

describe("strings files", () => {
  const resources = buildResources(discoveredStringFiles());

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("are in step in Arabic and English for every namespace, the design preview's included", () => {
    vi.stubEnv("VITE_DESIGN_PREVIEW", "1");
    const withPreview = buildResources(discoveredStringFiles());
    expect(Object.keys(withPreview.en)).toContain("design-preview");
    expect(stringsProblems(withPreview)).toEqual([]);
  });

  it("leave the design preview's strings out when its build flag is off (production)", () => {
    vi.stubEnv("VITE_DESIGN_PREVIEW", "");
    expect(Object.keys(buildResources(discoveredStringFiles()).en)).not.toContain("design-preview");
  });

  it("carry every shell key the spec lists, error codes and field reasons included", () => {
    const keys = [
      "brand",
      "loading",
      "home.building",
      "home.now",
      "language.switchTo",
      "language.switchLabel",
      "notFound.title",
      "notFound.body",
      "notFound.home",
      "error.title",
      "error.body",
      "error.reload",
      ...ERROR_CODES.map((code) => `errors.${code}`),
      ...FIELD_REASONS.map((reason) => `fieldErrors.${reason}`),
    ];
    for (const lang of ["ar", "en"] as const) {
      const app = resources[lang].app;
      for (const key of keys) {
        const value = key.split(".").reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], app);
        expect(typeof value, `${lang}:app:${key}`).toBe("string");
      }
    }
  });
});

describe("stringsProblems", () => {
  it("reports a key missing in one language, an empty value and an incomplete Arabic plural", () => {
    const resources = buildResources({
      "../features/sample/strings.en.json": {
        title: "Title",
        onlyEnglish: "x",
        blank: "",
        lesson_one: "{{count}} lesson",
        lesson_other: "{{count}} lessons",
      },
      "../features/sample/strings.ar.json": {
        title: "عنوان",
        blank: "فارغ",
        lesson_one: "درس",
        lesson_other: "{{count}} درس",
      },
    });
    expect(stringsProblems(resources)).toEqual([
      "ar:sample:lesson_zero is missing (plural)",
      "ar:sample:lesson_two is missing (plural)",
      "ar:sample:lesson_few is missing (plural)",
      "ar:sample:lesson_many is missing (plural)",
      "en:sample:blank is empty",
      "ar:sample:onlyEnglish is missing",
    ]);
  });

  it("accepts six Arabic plural forms against two English ones", () => {
    const ar = Object.fromEntries(
      ["zero", "one", "two", "few", "many", "other"].map((form) => [`lesson_${form}`, form]),
    );
    const resources = buildResources({
      "../features/sample/strings.en.json": { lesson_one: "lesson", lesson_other: "lessons" },
      "../features/sample/strings.ar.json": ar,
    });
    expect(stringsProblems(resources)).toEqual([]);
  });

  it("reports a namespace that exists in one language only", () => {
    const resources = buildResources({ "../features/solo/strings.en.json": { a: "A" } });
    expect(stringsProblems(resources)).toEqual(["ar:solo:a is missing"]);
  });
});
