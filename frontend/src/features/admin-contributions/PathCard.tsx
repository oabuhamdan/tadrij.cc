/** One path's card (A05). A path with no decided contribution shows a dash, not zero. */
import { useTranslation } from "react-i18next";
import { intlLocale } from "../../clock";
import { Avatar } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./PathCards.module.css";
import type { ContribCard } from "./useContribCards";

export function PathCard({ card }: { card: ContribCard }) {
  const { t } = useTranslation("admin-contributions");
  const { lang } = useLanguage();
  const number = new Intl.NumberFormat(intlLocale(lang), { maximumFractionDigits: 1 });
  const dash = t("cards.none");
  const owner = card.owner?.name[lang] ?? null;
  const title = card.title[lang];
  const rate = card.acceptance_percent;
  return (
    <li className={styles.card}>
      <section aria-label={title} className={styles.inner}>
        <div className={styles.head}>
          <Avatar name={owner ?? title} size={40} decorative />
          <span className={styles.who}>
            <strong className={styles.title}>{title}</strong>
            <span className={styles.owner}>{owner ? t("cards.owner", { name: owner }) : t("cards.noOwner")}</span>
          </span>
        </div>
        <dl className={styles.counters}>
          <Counter tone="accepted" label={t("cards.accepted")} value={number.format(card.accepted)} />
          <Counter tone="pending" label={t("cards.pending")} value={number.format(card.pending)} />
          <Counter
            tone="days"
            label={t("cards.days")}
            value={card.avg_review_days === null ? dash : number.format(card.avg_review_days)}
          />
        </dl>
        <div className={styles.rate}>
          <span className={styles.rateRow}>
            <span>{t("cards.rate")}</span>
            <strong>{rate === null ? dash : `${number.format(rate)}%`}</strong>
          </span>
          <span className={styles.track} aria-hidden="true">
            <span className={styles.bar} style={{ inlineSize: `${rate ?? 0}%` }} />
          </span>
        </div>
        {card.waiting_over_5_days > 0 ? (
          <span className={styles.warning}>{t("cards.warning", { count: card.waiting_over_5_days })}</span>
        ) : null}
      </section>
    </li>
  );
}

function Counter({ tone, label, value }: { tone: "accepted" | "pending" | "days"; label: string; value: string }) {
  return (
    <div className={`${styles.counter} ${styles[tone]}`}>
      <dt className={styles.label}>{label}</dt>
      <dd className={styles.value}>{value}</dd>
    </div>
  );
}
