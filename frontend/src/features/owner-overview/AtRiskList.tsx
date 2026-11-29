/** O01 "They may stop soon": the four students idle the longest, each with a profile link, and the link to the whole group. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Avatar } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./AtRiskList.module.css";
import { studentsLink } from "./editorLink";
import type { Overview } from "./useOverview";

type AtRiskItem = Overview["at_risk"]["items"][number];

function Row({ slug, item }: { slug: string; item: AtRiskItem }) {
  const { t } = useTranslation("owner-overview");
  const topic = useLocalized(item.last_finished.topic.title);
  const level = t(`overview.level.${item.last_finished.depth}`);
  return (
    <li className={styles.row}>
      <Avatar name={item.name} size={40} decorative />
      <span className={styles.who}>
        <strong className={styles.name}>{item.name}</strong>
        <span className={styles.at}>{t("overview.risk.stoppedAt", { topic, level })}</span>
      </span>
      <span className={styles.days}>{t("overview.risk.days", { count: item.days_inactive })}</span>
      <Link to={studentsLink(slug, { student: item.student_id })} aria-label={t("overview.risk.profileOf", { name: item.name })} className={styles.profile}>
        {t("overview.risk.profile")}
      </Link>
    </li>
  );
}

export function AtRiskList({ slug, atRisk }: { slug: string; atRisk: Overview["at_risk"] }) {
  const { t } = useTranslation("owner-overview");
  return (
    <section aria-labelledby="overview-risk" className={styles.card}>
      <div className={styles.head}>
        <div className={styles.titles}>
          <h2 id="overview-risk" className={styles.title}>
            {t("overview.risk.title")}
          </h2>
          <span className={styles.lead}>{t("overview.risk.lead")}</span>
        </div>
        {atRisk.total > 0 ? (
          <Link to={studentsLink(slug, { group: "risk" })} className={styles.all}>
            {t("overview.risk.all", { count: atRisk.total })}
          </Link>
        ) : null}
      </div>
      {atRisk.items.length === 0 ? (
        <p className={styles.empty}>{t("overview.risk.empty")}</p>
      ) : (
        <ul className={styles.list}>
          {atRisk.items.map((item) => (
            <Row key={item.student_id} slug={slug} item={item} />
          ))}
        </ul>
      )}
    </section>
  );
}
