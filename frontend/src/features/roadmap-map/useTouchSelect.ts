/**
 * Selecting a node: at once for mouse and keyboard, but after a short wait for a touch tap, so a
 * second tap (which centres the node, see `useViewport`) can cancel it. Design note: "Double-tap a node = centre it".
 */
import { useCallback, useEffect, useRef } from "react";

/** A touch tap waits this long for a second tap. */
const DOUBLE_TAP_WAIT_MS = 320;

export function useTouchSelect(onSelect: (slug: string) => void): {
  select: (slug: string, pointerType: string) => void;
  cancel: () => void;
} {
  const pending = useRef<number | undefined>(undefined);
  const cancel = useCallback(() => {
    window.clearTimeout(pending.current);
  }, []);
  useEffect(() => cancel, [cancel]);
  const select = (slug: string, pointerType: string) => {
    cancel();
    if (pointerType !== "touch") {
      onSelect(slug);
      return;
    }
    pending.current = window.setTimeout(() => {
      onSelect(slug);
    }, DOUBLE_TAP_WAIT_MS);
  };
  return { select, cancel };
}
