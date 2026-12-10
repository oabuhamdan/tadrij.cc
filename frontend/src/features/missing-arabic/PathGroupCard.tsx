/** One path's English-only resources: the path title, then a row per resource with its step, depth and the English source. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { roadmapPath } from "../../app/shell";
import { Card } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { safeHttpsUrl } from "../roadmap-map/safeUrl";
import type { PathGroup } from "./groupByPath";
import styles from "./PathGroupCard.module.css";
import type { MissingArabicItem } from "./useMissingArabic";

interface PathGroupCardProps {
  group: PathGroup;
  /** The path's contributions page is linked only while the community section is visible. */
  canContribute: boolean;
}

export function PathGroupCard({ group, canContribute }: PathGroupCardProps) {
  const { t } = useTranslation("missing-arabic");
  const { lang } = useLanguage();
  const headingId = `missing-${group.path.slug}`;
  const pathTitle = group.path.title[lang];
  return (
    <Card className={styles.card}>
      <div className={styles.header}>
        <h2 id={headingId} className={styles.title} dir="auto">
          <Link to={roadmapPath(group.path.slug)} className={styles.titleLink}>
            {pathTitle}
          </Link>
        </h2>
        {canContribute ? (
          <Link to={`${roadmapPath(group.path.slug)}/contributions`} className={styles.contribute}>
            {t("help.contribute")}
            <span className="visually-hidden"> {pathTitle}</span>
          </Link>
        ) : null}
      </div>
      <ul className={styles.rows} aria-labelledby={headingId}>
        {group.items.map((item, index) => (
          <ResourceRow key={`${item.topic.slug}-${item.depth}-${index}`} item={item} />
        ))}
      </ul>
    </Card>
  );
}

/** A resource: kind, title, "step · depth", the link to the English source and the link to the step. */
function ResourceRow({ item }: { item: MissingArabicItem }) {
  const { t } = useTranslation("missing-arabic");
  const { lang } = useLanguage();
  const source = safeHttpsUrl(item.resource.url);
  const title = item.resource.title[lang];
  const stepTitle = item.topic.title[lang];
  return (
    <li className={styles.row}>
      <span className={styles.text}>
        <span className={styles.kind}>{t(`kind.${item.resource.kind}`)}</span>
        <strong className={styles.resource} dir="auto">
          {title}
        </strong>
        <span className={styles.where}>
          {t("row.topic")}: <span dir="auto">{stepTitle}</span> · {t(`depth.${item.depth}`)}
        </span>
      </span>
      <span className={styles.actions}>
        {source ? (
          <a href={source} target="_blank" rel="noopener noreferrer" className={styles.action}>
            {t("row.source")}
            <span className="visually-hidden">
              {" "}
              {title} {t("row.opensNewTab")}
            </span>
          </a>
        ) : null}
        <Link to={`${roadmapPath(item.path.slug)}/${item.topic.slug}`} className={styles.step}>
          {t("row.step")}
          <span className="visually-hidden"> {stepTitle}</span>
        </Link>
      </span>
    </li>
  );
}
