/** Field chips (All plus one per field): a pressed button is the filter; used by Roadmaps, Trainers and onboarding. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import type { FieldLabel } from "./fieldParam";
import styles from "./FieldChips.module.css";

interface FieldChipsProps {
  fields: readonly FieldLabel[];
  value: string | undefined;
  onChange: (slug: string | undefined) => void;
}

function Chip({ pressed, label, onClick }: { pressed: boolean; label: string; onClick: () => void }) {
  return (
    <button type="button" aria-pressed={pressed} className={styles.chip} onClick={onClick}>
      {label}
    </button>
  );
}

function NamedChip({ field, value, onChange }: { field: FieldLabel } & Pick<FieldChipsProps, "value" | "onChange">) {
  const name = useLocalized(field.name);
  return (
    <Chip
      pressed={field.slug === value}
      label={name}
      onClick={() => {
        onChange(field.slug);
      }}
    />
  );
}

export function FieldChips({ fields, value, onChange }: FieldChipsProps) {
  const { t } = useTranslation("fields");
  return (
    <div role="group" aria-label={t("filter.label")} className={styles.group}>
      <Chip
        pressed={value === undefined}
        label={t("filter.all")}
        onClick={() => {
          onChange(undefined);
        }}
      />
      {fields.map((field) => (
        <NamedChip key={field.slug} field={field} value={value} onChange={onChange} />
      ))}
    </div>
  );
}
