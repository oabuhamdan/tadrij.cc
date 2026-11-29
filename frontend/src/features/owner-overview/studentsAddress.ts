/** The students page's state in the address: `?group=`, `?q=`, `?page=` and `?student=` (the owner panel keeps `?path=`). */
import type { StudentGroup } from "./useStudents";

const GROUPS: readonly StudentGroup[] = ["risk", "active", "new", "all"];

const MAX_QUERY = 80;
const MAX_ID = 2 ** 53 - 1;

/** `?group=` or "all" when missing or unknown. */
export function groupParam(value: string | null): StudentGroup {
  return GROUPS.find((group) => group === value) ?? "all";
}

/** `?q=` trimmed and cut to the API's 80 characters. */
export function queryParam(value: string | null): string {
  return (value ?? "").trim().slice(0, MAX_QUERY);
}

/** `?page=` as a whole number from 1, else 1. */
export function pageParam(value: string | null): number {
  const page = Number(value);
  return Number.isInteger(page) && page >= 1 && page <= 500 ? page : 1;
}

/** `?student=` as a positive whole id, else null (a hand-typed value is never sent as is). */
export function studentParam(value: string | null): number | null {
  if (value === null || !/^[1-9]\d{0,15}$/.test(value)) return null;
  const id = Number(value);
  return id <= MAX_ID ? id : null;
}
