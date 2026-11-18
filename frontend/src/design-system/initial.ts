/** The letter an avatar shows when there is no photo or portrait (spec feature 2). */

const graphemes = new Intl.Segmenter(undefined, { granularity: "grapheme" });

/**
 * The first user-perceived character of a name (an emoji stays whole), uppercased so a Latin
 * name shows a capital; Arabic has no case and is unchanged. Empty for a blank name.
 */
export function initialOf(name: string): string {
  const first = graphemes.segment(name.trim())[Symbol.iterator]().next();
  if (first.done) return "";
  return first.value.segment.toUpperCase();
}
