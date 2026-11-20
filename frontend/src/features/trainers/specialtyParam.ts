/** The specialty filter as it lives in the URL (`?specialty=`); nothing is saved. */
export const SPECIALTIES = ["frontend", "backend", "data", "devops"] as const;
export type Specialty = (typeof SPECIALTIES)[number];

/** The specialty named by the query value; anything else means All (undefined). */
export function parseSpecialty(value: string | null): Specialty | undefined {
  return SPECIALTIES.find((specialty) => specialty === value);
}
