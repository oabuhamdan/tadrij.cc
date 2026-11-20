/** The specialty chips (All, Frontend, Backend, Data, DevOps); the pressed one is the filter. */
import { useTranslation } from "react-i18next";
import styles from "./SpecialtyFilter.module.css";
import { SPECIALTIES, type Specialty } from "./specialtyParam";

interface SpecialtyFilterProps {
  value: Specialty | undefined;
  onChange: (next: Specialty | undefined) => void;
}

export function SpecialtyFilter({ value, onChange }: SpecialtyFilterProps) {
  const { t } = useTranslation();
  const options: (Specialty | undefined)[] = [undefined, ...SPECIALTIES];
  return (
    <div role="group" aria-label={t("trainers:filter.label")} className={styles.group}>
      {options.map((option) => (
        <button
          key={option ?? "all"}
          type="button"
          aria-pressed={option === value}
          className={styles.chip}
          onClick={() => {
            onChange(option);
          }}
        >
          {t(`trainers:filter.${option ?? "all"}`)}
        </button>
      ))}
    </div>
  );
}
