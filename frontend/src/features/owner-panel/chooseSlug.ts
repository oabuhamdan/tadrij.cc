/** Which path an owner-panel page shows: the `?path=` rule shared by every owner page. */

/** Mirrors the backend slug rule (`SLUG_PATTERN`), so a hand-typed `?path=` is never sent as is. */
const SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/;

/**
 * The owned path named by `requested`, else the first owned one. An admin who owns nothing opens
 * any path by `?path=<slug>` (roadmap item 14 spec: admins open the owner pages for any path).
 * `null` means "you own no path".
 */
export function chooseSlug(owned: readonly { slug: string }[], requested: string | null, isAdmin: boolean): string | null {
  const match = owned.find((path) => path.slug === requested);
  if (match) return match.slug;
  if (owned[0]) return owned[0].slug;
  if (isAdmin && requested !== null && SLUG.test(requested)) return requested;
  return null;
}
