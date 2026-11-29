/** Counts and percents: Latin digits with a thousands separator in both languages (design: numbers take IBM Plex Sans). */
const COUNT = new Intl.NumberFormat("en");

export function formatCount(n: number): string {
  return COUNT.format(n);
}
