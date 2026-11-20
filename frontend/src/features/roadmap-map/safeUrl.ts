/**
 * Stored resource links are shown only when they are absolute `https` addresses (CLAUDE.md
 * "Production and security": user URLs are checked before they are linked). The API already
 * nulls bad values; this is the second line of defence in the browser.
 */

/** The address when it parses as an `https` URL, else null (so no link is drawn). */
export function safeHttpsUrl(value: string | null | undefined): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === "https:" ? url.href : null;
  } catch {
    return null;
  }
}
