/** The side column: the path this step belongs to and its owner. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { roadmapPath } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import type { PathMapData } from "../roadmap-map/mapTypes";
import { OwnerRow } from "../roadmap-map/TopicBody";
import styles from "./TopicPage.module.css";

export function StepDetails({ path }: { path: PathMapData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (
    <aside className={styles.details} aria-labelledby="step-details-title">
      <h2 id="step-details-title" className={styles.detailsTitle}>
        {t("topic-page:details")}
      </h2>
      <p className={styles.partOf}>
        {t("topic-page:partOf")}{" "}
        <Link to={roadmapPath(path.slug)}>{path.title[lang]}</Link>
      </p>
      <OwnerRow owner={path.owner} />
    </aside>
  );
}
