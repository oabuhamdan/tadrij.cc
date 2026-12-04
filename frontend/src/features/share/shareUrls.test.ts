import { describe, expect, it } from "vitest";
import { canonicalShareAddress, shareLink, taggedAddress } from "./shareUrls";

const BASE = "https://tadrij.example";

describe("canonicalShareAddress", () => {
  it("uses the public origin and the language's address", () => {
    expect(canonicalShareAddress(BASE, "/roadmaps/web", "ar")).toBe("https://tadrij.example/roadmaps/web");
    expect(canonicalShareAddress(`${BASE}/`, "/roadmaps/web", "en")).toBe("https://tadrij.example/en/roadmaps/web");
  });
});

describe("taggedAddress", () => {
  it("adds the channel and medium", () => {
    expect(taggedAddress(`${BASE}/en/trainers/layla`, "copy")).toBe(
      "https://tadrij.example/en/trainers/layla?utm_source=copy&utm_medium=share",
    );
  });
});

describe("shareLink", () => {
  const address = `${BASE}/roadmaps/web`;
  const text = "مسار تطوير الويب & more?";
  const tagged = (channel: string) => encodeURIComponent(`${address}?utm_source=${channel}&utm_medium=share`);

  it("encodes Arabic and special characters for WhatsApp, X and LinkedIn", () => {
    const whatsapp = shareLink({ address, text, channel: "whatsapp" });
    expect(whatsapp.startsWith("https://wa.me/?text=")).toBe(true);
    expect(new URL(whatsapp).searchParams.get("text")).toBe(`${text} ${address}?utm_source=whatsapp&utm_medium=share`);

    const x = shareLink({ address, text, channel: "x" });
    expect(x).toBe(`https://twitter.com/intent/tweet?url=${tagged("x")}&text=${encodeURIComponent(text)}`);
    expect(new URL(x).searchParams.get("text")).toBe(text);

    expect(shareLink({ address, text, channel: "linkedin" })).toBe(
      `https://www.linkedin.com/sharing/share-offsite/?url=${tagged("linkedin")}`,
    );
  });
});
