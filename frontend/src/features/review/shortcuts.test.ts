import { describe, expect, it } from "vitest";
import { shortcutFor, type KeyPress } from "./shortcuts";

const press = (key: string, extra: Partial<KeyPress> = {}): KeyPress => ({
  key,
  ctrlKey: false,
  metaKey: false,
  altKey: false,
  typing: false,
  ...extra,
});

describe("shortcutFor", () => {
  it("maps the answer keys and undo, in either letter case", () => {
    expect(shortcutFor(press("1"))).toBe("accept");
    expect(shortcutFor(press("2"))).toBe("request_changes");
    expect(shortcutFor(press("3"))).toBe("duplicate");
    expect(shortcutFor(press("h"))).toBe("snooze");
    expect(shortcutFor(press("H"))).toBe("snooze");
    expect(shortcutFor(press("z"))).toBe("undo");
  });

  it("ignores other keys, typing and modifiers", () => {
    expect(shortcutFor(press("4"))).toBeNull();
    expect(shortcutFor(press("j"))).toBeNull();
    expect(shortcutFor(press("1", { typing: true }))).toBeNull();
    expect(shortcutFor(press("z", { ctrlKey: true }))).toBeNull();
    expect(shortcutFor(press("h", { metaKey: true }))).toBeNull();
    expect(shortcutFor(press("1", { altKey: true }))).toBeNull();
  });
});
