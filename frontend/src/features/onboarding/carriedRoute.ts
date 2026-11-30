/**
 * The route a visitor tried before signing up, read from the address (`?path=&depth=`, spec
 * feature 4, note `n_depth`). Only a well-formed slug and one of the three depth names survive;
 * anything else, or a repeated parameter, is dropped silently so a hand-edited link is harmless.
 */
import { DEPTHS, type Depth } from "../../design-system";
import { SLUG_MAX_LENGTH, SLUG_PATTERN } from "../fields/slug";

export interface CarriedRoute {
  path: string | null;
  depth: Depth | null;
}

function single(params: URLSearchParams, name: string): string | null {
  const values = params.getAll(name);
  return values.length === 1 ? (values[0] ?? null) : null;
}

/** The valid `path` and `depth` of `params`, each null when missing or invalid. */
export function parseCarriedRoute(params: URLSearchParams): CarriedRoute {
  const path = single(params, "path");
  const depth = single(params, "depth");
  return {
    path: path && path.length <= SLUG_MAX_LENGTH && SLUG_PATTERN.test(path) ? path : null,
    depth: DEPTHS.find((option) => option === depth) ?? null,
  };
}
