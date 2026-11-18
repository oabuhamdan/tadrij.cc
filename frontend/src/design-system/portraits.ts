/**
 * The twelve illustrated portraits of the `Avatar` board, keys p01..p12 in the board's order
 * (layla, sara, omar, yousef, reem, khaled, nour, muna, ahmad, hiba, sameer, rana). Traits are
 * data; colours live in `tokens.css` as `--illus-<key>-*`.
 */

export const PORTRAIT_KEYS = ["p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08", "p09", "p10", "p11", "p12"] as const;
export type PortraitKey = (typeof PORTRAIT_KEYS)[number];

export type HairStyle = "long" | "short" | "curly";

/** A portrait wears a hijab or shows a hair style; beard and glasses are extras. */
export type PortraitTraits =
  | { hijab: true; glasses?: boolean }
  | { hijab: false; hair: HairStyle; beard?: boolean; glasses?: boolean };

export const PORTRAITS: Record<PortraitKey, PortraitTraits> = {
  p01: { hijab: false, hair: "long" },
  p02: { hijab: true },
  p03: { hijab: false, hair: "short", beard: true, glasses: true },
  p04: { hijab: false, hair: "short" },
  p05: { hijab: true },
  p06: { hijab: false, hair: "short", beard: true, glasses: true },
  p07: { hijab: true },
  p08: { hijab: false, hair: "long", glasses: true },
  p09: { hijab: false, hair: "curly" },
  p10: { hijab: true },
  p11: { hijab: false, hair: "short", beard: true },
  p12: { hijab: false, hair: "long" },
};
