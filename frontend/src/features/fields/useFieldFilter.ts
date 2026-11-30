/** The field chosen on a catalogue page: read from `?field=`, resolved against the real fields, written back. */
import { useSearchParams } from "react-router";
import { chipFields, resolveField, type FieldOption } from "./fieldParam";
import { useFields } from "./useFields";

export interface FieldFilter {
  /** True until the field list answered, so the page waits before asking for cards. */
  pending: boolean;
  /** The fields with a chip; empty when the list failed (the page then shows everything). */
  chips: FieldOption[];
  /** The chosen field slug, or undefined for All. */
  selected: string | undefined;
  choose: (slug: string | undefined) => void;
}

/** Keeps other query parameters (such as `?depth=`) when the field changes. */
export function useFieldFilter(): FieldFilter {
  const [params, setParams] = useSearchParams();
  const fields = useFields();
  const all = fields.data ?? [];
  const choose = (slug: string | undefined) => {
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (slug) next.set("field", slug);
        else next.delete("field");
        return next;
      },
      { replace: true },
    );
  };
  return {
    pending: fields.isPending,
    chips: chipFields(all),
    selected: resolveField(params.get("field"), all),
    choose,
  };
}
