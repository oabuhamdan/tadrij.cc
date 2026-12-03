/** The level tabs of a topic and the open level: its content, the student's actions and checklist, or the visitor's sign-up prompt. The tabs only switch what is read, never the saved depth. */
import { useTranslation } from "react-i18next";
import { useViewer } from "../../app/shell";
import type { Depth } from "../../design-system";
import { DeeperComingSoon, LevelView } from "../roadmap-map/LevelView";
import { LevelTabs } from "../roadmap-map/LevelTabs";
import type { TopicDetailData } from "../roadmap-map/mapTypes";
import type { StudentExtras } from "../roadmap-map/studentExtras";
import { VisitorPrompt } from "../roadmap-map/TopicBody";
import styles from "./TopicPage.module.css";

interface LevelSectionProps {
  detail: TopicDetailData;
  level: Depth;
  tryOut: Depth;
  onLevel: (depth: Depth) => void;
  /** What a student's progress adds; undefined for a visitor. */
  student: StudentExtras | undefined;
}

export function LevelSection({
  detail,
  level,
  tryOut,
  onLevel,
  student,
}: LevelSectionProps) {
  const { t } = useTranslation();
  const { viewer } = useViewer();
  const available = detail.levels.length;
  const open = detail.levels.find((item) => item.depth === level);
  return (
    <section className={styles.levels} aria-label={t("topic-page:levels")}>
      {student?.lockedNote ? (
        <div className={styles.lockedNote}>{student.lockedNote}</div>
      ) : null}
      <LevelTabs
        chosen={level}
        tryOut={tryOut}
        available={available}
        onChange={onLevel}
      />
      <div
        id="level-panel"
        role="tabpanel"
        aria-labelledby={`level-tab-${level}`}
      >
        {open ? (
          <LevelView level={open} checklist={student?.checklist?.(open)} />
        ) : (
          <DeeperComingSoon />
        )}
        {open ? student?.levelFooter?.({ level: open, available, onLevel }) : null}
      </div>
      {viewer ? null : <VisitorPrompt />}
    </section>
  );
}
