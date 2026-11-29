/** "My paths": one row per path with a saved target (percent, depth stripes, link to the roadmap page). */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS } from "../../app/shell";
import { DEPTHS } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { CountUpPercent } from "./CountUpPercent";
import styles from "./MyPathsCard.module.css";
import { roadmapLink } from "./roadmapLink";
import type { PathRowData } from "./useDashboard";

function PathRow({ row }: { row: PathRowData }) {
  const { t } = useTranslation();
  const title = useLocalized(row.title);
  const depthIndex = DEPTHS.indexOf(row.target) + 1;
  return (
    <li>
      <Link to={roadmapLink(row.slug)} className={styles.row}>
        <span aria-hidden="true" className={styles.stripes}>
          {DEPTHS.map((depth, index) => (
            <span key={depth} className={`${styles.stripe} ${index < depthIndex ? styles.stripeOn : ""}`} />
          ))}
        </span>
        <span className={styles.body}>
          <strong className={styles.name} dir="auto">{title}</strong>
          <span className={styles.meta}>
            {t("dashboard:paths.meta", { depth: t(`design-system:depth.${row.target}`), count: row.started_topics })}
          </span>
        </span>
        <strong className={styles.percent}><CountUpPercent value={row.percent} /></strong>
      </Link>
    </li>
  );
}

export function MyPathsCard({ rows }: { rows: PathRowData[] }) {
  const { t } = useTranslation();
  return (
    <section className={styles.card} aria-labelledby="dashboard-paths">
      <div className={styles.head}>
        <h2 id="dashboard-paths" className={styles.heading}>{t("dashboard:paths.title")}</h2>
        <Link to={PUBLIC_PATHS.roadmaps} className={styles.add}>{t("dashboard:paths.add")}</Link>
      </div>
      <ul className={styles.list}>
        {rows.map((row) => <PathRow key={row.slug} row={row} />)}
      </ul>
    </section>
  );
}
