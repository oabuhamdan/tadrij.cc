/** The change chip on a KPI card (A01): "+640", "+12%", "-3%"; no chip when there is no change figure. */

export interface DeltaLabel {
  text: string;
  /** True for a drop: the chip turns red. */
  negative: boolean;
}

const LATIN = new Intl.NumberFormat("en");

/** `null` hides the chip (a percent against a previous period of zero is never shown). */
export function deltaLabel(change: number | null, isPercent: boolean): DeltaLabel | null {
  if (change === null) return null;
  const sign = change > 0 ? "+" : change < 0 ? "-" : "";
  const text = `${sign}${LATIN.format(Math.abs(change))}${isPercent ? "%" : ""}`;
  return { text, negative: change < 0 };
}
