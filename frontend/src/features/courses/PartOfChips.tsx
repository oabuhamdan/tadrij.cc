/** "Part of:" chips, one per roadmap topic the course feeds, each linking to that roadmap's map. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { roadmapPath } from "../../app/shell";
import { useLocalized } from "../../i18n/localized";
import styles from "./PartOfChips.module.css";
import type { CourseDetailData } from "./useCourse";

type PartData = CourseDetailData["parts"][number];

export function PartOfChips({ parts }: { parts: PartData[] }) {
  const { t } = useTranslation();
  if (parts.length === 0) return null;
  return (
    <div className={styles.row}>
      <span className={styles.label}>{t("courses:course.partOf")}</span>
      {parts.map((part) => (
        <PartChip key={`${part.path.slug}/${part.topic.slug}`} part={part} />
      ))}
    </div>
  );
}

/** "Web Development › JavaScript basics · Essentials, Mastery". */
function PartChip({ part }: { part: PartData }) {
  const { t } = useTranslation();
  const path = useLocalized(part.path.title);
  const topic = useLocalized(part.topic.title);
  const levels = part.levels
    .map((level) => t(`design-system:depth.${level}`))
    .join(t("courses:course.levelSeparator"));
  return (
    <Link
      className={styles.chip}
      to={`${roadmapPath(part.path.slug)}?topic=${encodeURIComponent(part.topic.slug)}`}
    >
      {`${path} › ${topic} · ${levels}`}
    </Link>
  );
}
