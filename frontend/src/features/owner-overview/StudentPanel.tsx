/** O02 side panel: the chosen student's name, joined month, status, route position, eight weeks of activity and a hint. */
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Avatar, ErrorState, LoadingState } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { useLanguage } from "../../i18n/useLanguage";
import { FlagChip } from "./FlagChip";
import { joinedMonth } from "./joinedMonth";
import { currentStopSlug, positionDots } from "./positionDots";
import styles from "./StudentPanel.module.css";
import { relativeDays } from "./relativeDays";
import type { StudentDetail, useStudent } from "./useStudents";

type HintOf = StudentDetail["hint"];

function Hint({ hint }: { hint: HintOf }) {
  const { t } = useTranslation("owner-overview");
  const topic = useLocalized(hint.topic?.title ?? { ar: "", en: "" });
  const level = t(`overview.level.${hint.depth ?? 1}`);
  return <span>{t(`students.hint.${hint.code}`, { topic, level, count: hint.days ?? 0 })}</span>;
}

function Position({ student }: { student: StudentDetail }) {
  const { t } = useTranslation("owner-overview");
  const { lang } = useLanguage();
  const dots = positionDots(student.stops);
  const at = student.stops.find((stop) => stop.slug === currentStopSlug(student.stops));
  return (
    <div className={styles.block}>
      <span className={styles.caption}>{t("students.panel.position")}</span>
      <ol className={styles.dots} aria-label={t("students.panel.positionList")}>
        {dots.map((dot, index) => {
          const title = student.stops[index]?.title[lang] ?? "";
          const label = t(`students.panel.stop.${dot.state}`, { title });
          return (
            <li key={dot.slug} className={styles.dotItem}>
              <span role="img" aria-label={label} title={title} className={`${styles.dot} ${styles[dot.state]}`} aria-current={dot.state === "current" ? "step" : undefined} />
              {dot.hasSegment ? <span aria-hidden="true" className={dot.state === "done" ? `${styles.segment} ${styles.segmentDone}` : styles.segment} /> : null}
            </li>
          );
        })}
      </ol>
      {at ? <span>{t("students.panel.nowAt", { topic: at.title[lang] })}</span> : null}
    </div>
  );
}

function Weeks({ student }: { student: StudentDetail }) {
  const { t } = useTranslation("owner-overview");
  const max = Math.max(1, ...student.weeks);
  return (
    <div className={styles.block}>
      <span className={styles.caption}>{t("students.panel.weeks")}</span>
      <div aria-hidden="true" className={styles.weeks}>
        {student.weeks.map((count, index) => (
          <span key={index} className={count > 0 ? `${styles.week} ${styles.weekOn}` : styles.week} style={{ blockSize: `${Math.max(4, Math.round((count / max) * 44))}px` }} />
        ))}
      </div>
      <span className={styles.small}>{t("students.panel.activeWeeks", { n: student.active_weeks })}</span>
    </div>
  );
}

function Loaded({ student }: { student: StudentDetail }) {
  const { t } = useTranslation("owner-overview");
  const { lang } = useLanguage();
  const activity = relativeDays(student.days_inactive);
  const joined = joinedMonth(student.joined_on, lang) ?? student.joined_on;
  const last =
    activity.kind === "never" ? null : activity.kind === "days" ? t("students.activity.days", { count: activity.count }) : t(`students.activity.${activity.kind}`);
  return (
    <>
      <div className={styles.who}>
        <Avatar name={student.name} size={56} decorative />
        <span className={styles.text}>
          <h2 className={styles.name}>{student.name}</h2>
          <span className={styles.small}>{t("students.panel.joined", { month: joined })}</span>
        </span>
      </div>
      <div className={styles.status}>
        <FlagChip flag={student.flag} large />
        {last ? <span className={styles.small}>{t("students.panel.lastActivity", { when: last })}</span> : null}
      </div>
      <Position student={student} />
      <Weeks student={student} />
      <div className={styles.hint}>
        <strong className={styles.hintTitle}>{t("students.panel.hintTitle")}</strong>
        <Hint hint={student.hint} />
      </div>
    </>
  );
}

export function StudentPanel({ query }: { query: ReturnType<typeof useStudent> }) {
  const { t } = useTranslation("owner-overview");
  const { data, error } = query;
  let body = null;
  if (data) body = <Loaded student={data} />;
  else if (error instanceof ApiError && error.status === 404) body = <p className={styles.notFound}>{t("students.panel.notFound")}</p>;
  else if (error)
    body = <ErrorState title={t("students.panel.error.title")} body={t("students.panel.error.body")} onRetry={() => void query.refetch()} />;
  else body = <LoadingState label={t("students.panel.loading")} />;
  return (
    <aside aria-label={t("students.panel.label")} aria-busy={query.isPending} className={styles.panel}>
      {body}
    </aside>
  );
}
