/** O02 table: a real table with header cells; a row is selected by its name button (Enter or Space) or by a click anywhere on it. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { useLanguage } from "../../i18n/useLanguage";
import { formatReviewDate } from "../roadmap-map/reviewDate";
import { FlagChip } from "./FlagChip";
import styles from "./StudentsTable.module.css";
import { relativeDays } from "./relativeDays";
import type { StudentRow } from "./useStudents";

const DEPTHS = [1, 2, 3] as const;

function LastFinished({ finished }: { finished: StudentRow["last_finished"] }) {
  const { t } = useTranslation("owner-overview");
  const topic = useLocalized(finished?.topic.title ?? { ar: "", en: "" });
  if (!finished) return <span className={styles.muted}>{t("students.notStarted")}</span>;
  return <span>{t("students.lastFinished", { topic, level: t(`overview.level.${finished.depth}`) })}</span>;
}

function Depth({ depth }: { depth: number }) {
  const { t } = useTranslation("owner-overview");
  return (
    <span role="img" aria-label={t("students.depthAria", { depth })} className={styles.stripes}>
      {DEPTHS.map((step) => (
        <span key={step} className={step <= depth ? `${styles.stripe} ${styles.stripeOn}` : styles.stripe} />
      ))}
    </span>
  );
}

function LastActivity({ row }: { row: StudentRow }) {
  const { t } = useTranslation("owner-overview");
  const { lang } = useLanguage();
  const label = relativeDays(row.days_inactive);
  if (label.kind === "never") return <span className={styles.muted}>{t("students.activity.never")}</span>;
  const text = label.kind === "days" ? t("students.activity.days", { count: label.count }) : t(`students.activity.${label.kind}`);
  const date = row.last_activity_on ? formatReviewDate(row.last_activity_on, lang) : null;
  return (
    <span title={date ?? undefined} className={row.flag === "risk" ? styles.warn : styles.muted}>
      {text}
    </span>
  );
}

interface RowProps {
  row: StudentRow;
  selected: boolean;
  onSelect: (id: number) => void;
}

function Row({ row, selected, onSelect }: RowProps) {
  return (
    <tr
      className={selected ? `${styles.row} ${styles.selected}` : styles.row}
      onClick={() => {
        onSelect(row.student_id);
      }}
    >
      <th scope="row" className={styles.student}>
        <button
          type="button"
          aria-current={selected ? "true" : undefined}
          className={styles.open}
          onClick={(event) => {
            event.stopPropagation();
            onSelect(row.student_id);
          }}
        >
          <Avatar name={row.name} size={36} decorative />
          <span className={styles.who}>
            <strong className={styles.name}>{row.name}</strong>
            <FlagChip flag={row.flag} />
          </span>
        </button>
      </th>
      <td className={styles.at}>
        <LastFinished finished={row.last_finished} />
      </td>
      <td>
        <Depth depth={row.target_depth} />
      </td>
      <td>
        <span className={styles.progress}>
          <span className={styles.track} aria-hidden="true">
            <span className={styles.fill} style={{ inlineSize: `${row.percent}%` }} />
          </span>
          <strong className={styles.percent}>{`${row.percent}%`}</strong>
        </span>
      </td>
      <td>
        <LastActivity row={row} />
      </td>
    </tr>
  );
}

interface StudentsTableProps {
  rows: StudentRow[];
  selectedId: number | null;
  onSelect: (id: number) => void;
}

export function StudentsTable({ rows, selectedId, onSelect }: StudentsTableProps) {
  const { t } = useTranslation("owner-overview");
  return (
    <div className={styles.scroll}>
      <table className={styles.table}>
        <caption className="visually-hidden">{t("students.table.caption")}</caption>
        <thead>
          <tr>
            <th scope="col">{t("students.columns.student")}</th>
            <th scope="col">{t("students.columns.lastFinished")}</th>
            <th scope="col">{t("students.columns.depth")}</th>
            <th scope="col">{t("students.columns.progress")}</th>
            <th scope="col">{t("students.columns.activity")}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <Row key={row.student_id} row={row} selected={row.student_id === selectedId} onSelect={onSelect} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Grey rows shaped like the table while the first page loads. */
export function StudentsTableSkeleton() {
  return (
    <div className={styles.skeleton} aria-hidden="true">
      {[0, 1, 2, 3, 4, 5].map((index) => (
        <span key={index} className={styles.skeletonRow} />
      ))}
    </div>
  );
}
