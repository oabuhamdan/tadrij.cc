import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { toDate } from "../../clock/clockSource";
import { consent } from "./consent";
import { defineTag, resetTagForTests, sendPageView, trackEvent } from "./tag";

type Call = unknown[];

function installWindow() {
  const layer: unknown[] = [];
  vi.stubGlobal("window", { dataLayer: layer, location: { origin: "https://tadrij.example" } });
  return layer;
}

/** The commands pushed to dataLayer, each as its array of arguments. */
function commands(layer: unknown[]): Call[] {
  return layer.map((entry) => Array.from(entry as ArrayLike<unknown>));
}

describe("the tag", () => {
  beforeEach(() => {
    resetTagForTests();
    consent.choose("denied");
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("states every storage type denied before configuring, once", () => {
    const layer = installWindow();
    defineTag("G-TEST123456", toDate(0));
    defineTag("G-TEST123456", toDate(0));
    const [first, second, third] = commands(layer);
    expect(first).toEqual(["consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "denied" }]);
    expect(second?.[0]).toBe("js");
    expect(third).toEqual(["config", "G-TEST123456", { send_page_view: false, allow_google_signals: false, allow_ad_personalization_signals: false }]);
    expect(layer).toHaveLength(3);
  });

  it("refuses a malformed ID", () => {
    const layer = installWindow();
    defineTag("UA-1", toDate(0));
    expect(layer).toHaveLength(0);
  });

  it("sends key events and page views only after consent", () => {
    const layer = installWindow();
    defineTag("G-TEST123456", toDate(0));
    trackEvent({ name: "sign_up" });
    sendPageView("/roadmaps");
    expect(layer).toHaveLength(3);
    consent.choose("granted");
    trackEvent({ name: "share", channel: "whatsapp" });
    sendPageView("/en/roadmaps");
    expect(commands(layer).slice(3)).toEqual([
      ["event", "share", { channel: "whatsapp" }],
      ["event", "page_view", { page_path: "/en/roadmaps", page_location: "https://tadrij.example/en/roadmaps" }],
    ]);
  });

  it("does nothing when analytics is off", () => {
    const layer = installWindow();
    consent.choose("granted");
    trackEvent({ name: "start_path" });
    expect(layer).toHaveLength(0);
  });
});
