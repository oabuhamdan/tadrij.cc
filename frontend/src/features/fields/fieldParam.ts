/** The field filter as it lives in the URL (`?field=<slug>`); nothing is saved. */
import { SLUG_MAX_LENGTH, SLUG_PATTERN } from "./slug";

/** What a chip needs to be drawn. */
export interface FieldLabel {
  slug: string;
  name: { ar: string; en: string };
}

export interface FieldOption extends FieldLabel {
  path_count: number;
}

/** The field slug named by the query value when it is a well-formed slug; anything else is undefined. */
export function parseFieldParam(value: string | null): string | undefined {
  if (value === null || value.length > SLUG_MAX_LENGTH || !SLUG_PATTERN.test(value)) return undefined;
  return value;
}

/** The field the query value names among `fields`; a missing or unknown one means All (undefined). */
export function resolveField(value: string | null, fields: readonly FieldOption[]): string | undefined {
  const slug = parseFieldParam(value);
  return fields.some((field) => field.slug === slug) ? slug : undefined;
}

/** The fields worth a chip: those with at least one live or coming-soon path. */
export function chipFields<T extends FieldOption>(fields: readonly T[]): T[] {
  return fields.filter((field) => field.path_count > 0);
}
