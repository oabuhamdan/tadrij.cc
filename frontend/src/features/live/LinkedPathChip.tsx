/** The chip "Web Development › JavaScript essentials · Essentials", linking to the path's map. */
import { Link } from "react-router";
import { useTranslation } from "react-i18next";
import { roadmapPath } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./LinkedPathChip.module.css";
import type { LiveSessionDetailData } from "./useLiveSession";

export function LinkedPathChip({
  linked,
}: {
  linked: LiveSessionDetailData["linked"];
}) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const parts = [linked.path.title[lang]];
  if (linked.topic) parts.push(linked.topic.title[lang]);
  const trail = parts.join(" › ");
  const label = linked.level
    ? `${trail} · ${t(`design-system:depth.${linked.level}`)}`
    : trail;
  return (
    <Link to={roadmapPath(linked.path.slug)} className={styles.chip}>
      {label}
    </Link>
  );
}
