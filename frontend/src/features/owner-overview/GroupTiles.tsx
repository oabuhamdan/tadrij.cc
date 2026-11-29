/** O02 group tiles: four aria-pressed buttons with the cohort counts (the counts ignore the group and the search). */
import { useTranslation } from "react-i18next";
import { formatCount } from "./numberFormat";
import styles from "./GroupTiles.module.css";
import { STUDENT_GROUPS, type StudentCounts, type StudentGroup } from "./useStudents";

interface GroupTilesProps {
  group: StudentGroup;
  counts: StudentCounts | null;
  onGroup: (group: StudentGroup) => void;
}

export function GroupTiles({ group, counts, onGroup }: GroupTilesProps) {
  const { t } = useTranslation("owner-overview");
  return (
    <div role="group" aria-label={t("students.groups.label")} className={styles.grid}>
      {STUDENT_GROUPS.map((key) => {
        const on = key === group;
        return (
          <button
            key={key}
            type="button"
            aria-pressed={on}
            className={on ? `${styles.tile} ${styles.on}` : styles.tile}
            onClick={() => {
              onGroup(key);
            }}
          >
            <span className={styles.top}>
              <span className={styles.label}>{t(`students.groups.${key}.label`)}</span>
              <span className={`${styles.mark} ${styles[key]}`} aria-hidden="true" />
            </span>
            <strong className={styles.count}>{counts ? formatCount(counts[key]) : "-"}</strong>
            <span className={styles.hint}>{t(`students.groups.${key}.hint`)}</span>
          </button>
        );
      })}
    </div>
  );
}
