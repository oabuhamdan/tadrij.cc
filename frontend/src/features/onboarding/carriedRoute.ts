/**
 * The route a visitor tried before signing up, read from the address (`?path=&depth=`, spec
 * feature 4, note `n_depth`). Only a well-formed slug and one of the three depth names survive;
 * anything else, or a repeated parameter, is dropped silently so a hand-edited link is harmless.
 */
import { DEPTHS, type Depth } from "../../design-system";
import type { Goal } from "./onboardingFlow";

export const SLUG_MAX_LENGTH = 64;
const SLUG_PATTERN = /^[a-z0-9]+(-[a-z0-9]+)*$/;

export interface CarriedRoute {
  path: string | null;
  depth: Depth | null;
}

/** Same table as the backend's `GOAL_PATHS`: the goal a carried path stands for. */
const PATH_GOALS: Readonly<Record<string, Goal>> = {
  "web-development": "web",
  "data-analysis": "data",
};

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

/** The goal a carried path preselects, or null for any other path. */
export function goalOfPath(path: string | null): Goal | null {
  return (path && PATH_GOALS[path]) || null;
}
