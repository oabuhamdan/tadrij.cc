/** The change chip of a KPI card (O01): its text by the kind of change the API reports. */

export type ChangeKind = "count" | "share" | "points" | "percent";

export interface ChangeLabel {
  text: string;
  /** True for a drop: the chip turns red. */
  negative: boolean;
}

const LATIN = new Intl.NumberFormat("en");

function signed(change: number): string {
  return `${change > 0 ? "+" : change < 0 ? "-" : ""}${LATIN.format(Math.abs(change))}`;
}

/**
 * `+2` (count), `50%` (share, no sign), `+3 pts` (points; `pointsWord` is the translated "pts")
 * and `+12%` (percent against the previous period). `null` change shows no chip.
 */
export function changeLabel(change: number | null, kind: ChangeKind, pointsWord: string): ChangeLabel | null {
  if (change === null) return null;
  const negative = change < 0;
  switch (kind) {
    case "count":
      return { text: signed(change), negative };
    case "share":
      return { text: `${LATIN.format(change)}%`, negative };
    case "points":
      return { text: `${signed(change)} ${pointsWord}`, negative };
    case "percent":
      return { text: `${signed(change)}%`, negative };
  }
}
