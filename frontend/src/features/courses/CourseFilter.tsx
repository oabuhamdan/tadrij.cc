/** The roadmap pills above the grid: "All courses" and one per roadmap that has courses; the choice is `aria-pressed`. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import styles from "./CourseFilter.module.css";
import { useCoursePaths } from "./useCoursePaths";

interface CourseFilterProps {
  /** The chosen roadmap slug, or null for all courses. */
  value: string | null;
  onChange: (slug: string | null) => void;
}

export function CourseFilter({ value, onChange }: CourseFilterProps) {
  const { t } = useTranslation();
  const paths = useCoursePaths();
  return (
    <div
      role="group"
      aria-label={t("courses:filter.label")}
      className={styles.group}
    >
      <Pill
        pressed={value === null}
        onClick={() => {
          onChange(null);
        }}
      >
        {t("courses:filter.all")}
      </Pill>
      {paths.data?.map((path) => (
        <PathPill
          key={path.slug}
          title={path.title}
          pressed={value === path.slug}
          onClick={() => {
            onChange(path.slug);
          }}
        />
      ))}
    </div>
  );
}

function PathPill({
  title,
  pressed,
  onClick,
}: {
  title: { ar: string; en: string };
  pressed: boolean;
  onClick: () => void;
}) {
  const label = useLocalized(title);
  return (
    <Pill pressed={pressed} onClick={onClick}>
      {label}
    </Pill>
  );
}

function Pill({
  pressed,
  onClick,
  children,
}: {
  pressed: boolean;
  onClick: () => void;
  children: string;
}) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={styles.pill}
    >
      {children}
    </button>
  );
}
