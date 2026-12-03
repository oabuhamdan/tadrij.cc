/**
 * The level being read on a topic page: `?level=`, else the student's saved target, else the
 * visitor's `?depth=` try-out, cut back to the deepest written level (`chosenDepth`). Switching
 * only rewrites `?level=` (replace, no history entry); the saved depth is never touched here.
 */
import { useSearchParams } from "react-router";
import type { Depth } from "../../design-system";
import { parseDepth } from "../roadmaps/depthParam";
import { chosenDepth, parseLevel } from "../roadmap-map/levelChoice";

export interface LevelParam {
  /** The depth the page offers as the viewer's own: the saved target, else `?depth=`. */
  tryOut: Depth;
  level: Depth;
  setLevel: (level: Depth) => void;
}

export function useLevelParam(
  savedTarget: Depth | null,
  available: number,
): LevelParam {
  const [params, setParams] = useSearchParams();
  const tryOut = savedTarget ?? parseDepth(params.get("depth"));
  const level = chosenDepth(parseLevel(params.get("level")), tryOut, available);
  const setLevel = (next: Depth) => {
    const nextParams = new URLSearchParams(params);
    nextParams.set("level", next);
    setParams(nextParams, { replace: true });
  };
  return { tryOut, level, setLevel };
}
