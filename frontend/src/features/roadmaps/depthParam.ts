/** The depth switch's value as it lives in the URL (`?depth=`); nothing is saved (note `n_depth`). */
import { DEPTHS, type Depth } from "../../design-system";

/** The depth named by the query value; anything else is Essentials. */
export function parseDepth(value: string | null): Depth {
  return DEPTHS.find((depth) => depth === value) ?? "essentials";
}
