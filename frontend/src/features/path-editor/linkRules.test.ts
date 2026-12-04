import { describe, expect, it } from "vitest";
import {
  hasErrors,
  serverErrorsByRow,
  validateLink,
  type LinkDraft,
} from "./linkRules";

const ok: LinkDraft = {
  kind: "discord",
  label: { ar: "مجتمع", en: "Community" },
  url: "https://discord.gg/tadrij",
};

describe("validateLink", () => {
  it("accepts a link whose host belongs to its kind", () => {
    expect(hasErrors(validateLink(ok))).toBe(false);
    expect(
      hasErrors(
        validateLink({ ...ok, kind: "youtube", url: "https://youtu.be/abc" }),
      ),
    ).toBe(false);
  });

  it("accepts any https host for the general kind", () => {
    expect(
      validateLink({ ...ok, kind: "link", url: "https://example.org/a?b=1" }),
    ).toEqual({});
  });

  it("refuses a host of another kind", () => {
    expect(validateLink({ ...ok, kind: "telegram" }).url).toBe(
      "link_host_mismatch",
    );
  });

  it.each([
    "http://discord.gg/x",
    "https://",
    "https://u:p@discord.gg/x",
    "https://127.0.0.1/x",
    "https://localhost/x",
    "discord.gg",
    "https://a b.com",
  ])("refuses %s", (url) => {
    expect(validateLink({ ...ok, kind: "link", url }).url).toBe("invalid_url");
  });

  it("limits the url to 2048 characters", () => {
    const path = (n: number) => `https://example.org/${"a".repeat(n - 20)}`;
    expect(
      validateLink({ ...ok, kind: "link", url: path(2048) }).url,
    ).toBeUndefined();
    expect(validateLink({ ...ok, kind: "link", url: path(2049) }).url).toBe(
      "invalid_url",
    );
  });

  it("requires both labels, at most 80 characters", () => {
    expect(validateLink({ ...ok, label: { ar: " ", en: "x" } }).labelAr).toBe(
      "required",
    );
    expect(validateLink({ ...ok, label: { ar: "x", en: "" } }).labelEn).toBe(
      "required",
    );
    expect(
      validateLink({
        ...ok,
        label: { ar: "x".repeat(80), en: "x".repeat(81) },
      }),
    ).toEqual({ labelEn: "too_long" });
  });
});

describe("serverErrorsByRow", () => {
  it("maps dotted field names to rows", () => {
    const rows = serverErrorsByRow({
      "links.2.url": "link_host_mismatch",
      "links.0.label.ar": "too_long",
      other: "x",
    });
    expect(rows.get(2)).toEqual({ url: "link_host_mismatch" });
    expect(rows.get(0)).toEqual({ labelAr: "too_long" });
    expect(rows.size).toBe(2);
  });
});
