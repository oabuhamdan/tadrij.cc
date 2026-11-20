/** The path chips of P06 (All + the live paths that have sessions); the pressed one is the filter. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./PathFilter.module.css";
import { useLivePaths } from "./useLiveSessions";

interface PathFilterProps {
  value: string | undefined;
  onChange: (next: string | undefined) => void;
}

export function PathFilter({ value, onChange }: PathFilterProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const paths = useLivePaths().data ?? [];
  const options: { slug: string | undefined; label: string }[] = [
    { slug: undefined, label: t("live:filter.all") },
    ...paths.map((path) => ({ slug: path.slug, label: path.title[lang] })),
  ];
  return (
    <div
      role="group"
      aria-label={t("live:filter.label")}
      className={styles.group}
    >
      {options.map((option) => (
        <button
          key={option.slug ?? "all"}
          type="button"
          aria-pressed={option.slug === value}
          className={styles.chip}
          onClick={() => {
            onChange(option.slug);
          }}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
