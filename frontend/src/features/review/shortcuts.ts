/** The keys of the review screen (design O06): 1, 2, 3, H answer, Z undoes. J and K are `useSelectionKeys`'. Pure so it is tested alone. */
import type { ReviewDecision } from "./reviewTypes";

export type Shortcut = ReviewDecision | "undo";

export interface KeyPress {
  key: string;
  ctrlKey: boolean;
  metaKey: boolean;
  altKey: boolean;
  /** True when the key was pressed inside a text field, select or editable element. */
  typing: boolean;
}

const KEYS: Record<string, Shortcut> = {
  "1": "accept",
  "2": "request_changes",
  "3": "duplicate",
  h: "snooze",
  z: "undo",
};

/** What a key press asks for, or null: ignored while typing and with a modifier (design O06). */
export function shortcutFor(press: KeyPress): Shortcut | null {
  if (press.typing || press.ctrlKey || press.metaKey || press.altKey) return null;
  return KEYS[press.key.toLowerCase()] ?? null;
}
