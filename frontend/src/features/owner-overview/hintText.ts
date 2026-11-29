/** The sentence under a stop's levels (O01): chosen from the API's hint code, written in the strings files, never by hand. */

export interface HintCode {
  code: "no_data" | "weak_level" | "healthy" | "watch";
  depth: number | null;
  rate: number | null;
}

export interface HintText {
  /** Key under `overview.hint.` in the strings files. */
  key: "noData" | "weakLevel" | "healthy" | "watch";
  /** Values the sentence needs; `depth` 1 to 3 names the level, `rate` is a percent. */
  values: { depth: number; rate: number };
}

const KEYS: Record<HintCode["code"], HintText["key"]> = {
  no_data: "noData",
  weak_level: "weakLevel",
  healthy: "healthy",
  watch: "watch",
};

/** A `weak_level` hint always carries its depth and rate; the others ignore them. */
export function hintText(hint: HintCode): HintText {
  return { key: KEYS[hint.code], values: { depth: hint.depth ?? 1, rate: hint.rate ?? 0 } };
}
