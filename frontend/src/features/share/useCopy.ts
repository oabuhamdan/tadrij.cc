/** Copies text to the clipboard and reports whether it worked, so the screen can say "Copied" or offer the text to select. */
import { useCallback, useState } from "react";

export type CopyState = "idle" | "copied" | "blocked";

export interface Copier {
  state: CopyState;
  /** Writes `text` to the clipboard; resolves true when it was copied. */
  copy: (text: string) => Promise<boolean>;
  reset: () => void;
}

export function useCopy(): Copier {
  const [state, setState] = useState<CopyState>("idle");
  const copy = useCallback(async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setState("copied");
      return true;
    } catch {
      setState("blocked");
      return false;
    }
  }, []);
  const reset = useCallback(() => {
    setState("idle");
  }, []);
  return { state, copy, reset };
}
