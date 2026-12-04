/**
 * README.md "Media": display components only draw a URL that is an absolute `https:` URL (the
 * API sends full media URLs; the CSP limits the hosts). Anything else is ignored and the
 * illustration is drawn instead.
 */
export function httpsUrlOrNull(value: string | null | undefined): string | null {
  if (!value) return null;
  try {
    return new URL(value).protocol === "https:" ? value : null;
  } catch {
    return null;
  }
}
