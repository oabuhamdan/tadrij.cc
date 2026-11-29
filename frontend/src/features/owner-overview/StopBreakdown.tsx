/** The selected stop of the health trail: verdict, the three level bars, the rule-based hint and the editor link. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useLocalized } from "../../i18n/localized";
import { editorLink } from "./editorLink";
import { hintText } from "./hintText";
import styles from "./StopBreakdown.module.css";
import type { StopHealth } from "./useOverview";

export function StopBreakdown({ slug, stop }: { slug: string; stop: StopHealth }) {
  const { t } = useTranslation("owner-overview");
  const title = useLocalized(stop.title);
  const hint = hintText(stop.hint);
  const hintValues = { ...hint.values, level: t(`overview.level.${hint.values.depth}`) };
  return (
    <div role="region" aria-label={t("overview.health.selected")} className={styles.box}>
      <div className={styles.who}>
        <span className={styles.caption}>{t("overview.health.selected")}</span>
        <strong className={styles.name}>{title}</strong>
        <span className={`${styles.verdict} ${styles[stop.state]}`}>{t(`overview.health.verdict.${stop.state}`)}</span>
      </div>
      <ul className={styles.levels}>
        {stop.levels.map((level) => (
          <li key={level.depth} className={styles.level}>
            <span>{t(`overview.level.${level.depth}`)}</span>
            <span aria-hidden="true" className={styles.track}>
              <span
                className={level.needs_update ? `${styles.fill} ${styles.weak}` : styles.fill}
                style={{ inlineSize: `${level.offered ? (level.share ?? 0) : 0}%` }}
              />
            </span>
            <strong className={styles.value}>
              {level.offered ? `${level.share ?? 0}%` : t("overview.health.notAvailable")}
              {level.needs_update ? <span className="visually-hidden">, {t("overview.health.needsUpdate")}</span> : null}
            </strong>
          </li>
        ))}
      </ul>
      <div className={styles.advice}>
        <span className={styles.hint}>{t(`overview.hint.${hint.key}`, hintValues)}</span>
        <Link to={editorLink(slug, stop.slug, stop.hint.code === "weak_level" ? stop.hint.depth : null)} className={styles.editor}>
          {t("overview.health.openEditor")}
        </Link>
      </div>
    </div>
  );
}
