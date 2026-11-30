/** The open suggestion (O06 detail): author and trust, where it would go, the link and the author's reason, the checks and any duplicate warning. */
import { useTranslation } from "react-i18next";
import { Avatar, DEPTHS, Thumb } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { safeHttpsUrl } from "../roadmap-map/safeUrl";
import { DecisionPanel } from "./DecisionPanel";
import { ChecksGrid } from "./ChecksGrid";
import { DuplicateWarning } from "./DuplicateWarning";
import styles from "./ReviewDetail.module.css";
import type { ReviewItem } from "./reviewTypes";
import type { DecisionFlow } from "./useDecisionFlow";

export function ReviewDetail({ item, flow }: { item: ReviewItem; flow: DecisionFlow }) {
  const { t } = useTranslation("review");
  const { lang } = useLanguage();
  const { author } = item;
  const level = t(`design-system:depth.${DEPTHS[item.depth - 1] ?? DEPTHS[0]}`);
  const topic = item.topic.title[lang];
  const href = safeHttpsUrl(item.url);
  const history =
    author.decided === 0
      ? t("detail.firstContribution")
      : t("detail.history", {
          accepted: author.accepted,
          decided: author.decided,
        });

  return (
    <section className={styles.detail} aria-label={t("detail.label")}>
      <div className={styles.author}>
        <Avatar name={author.name} size={52} decorative />
        <span className={styles.who}>
          <strong className={styles.name}>{author.name}</strong>
          <span className={styles.history}>{history}</span>
        </span>
        <span className={styles.trust}>{t(`detail.trust.${author.trust}`)}</span>
      </div>

      <div className={styles.heading}>
        <span className={styles.suggests}>{t("detail.suggests", { topic, level })}</span>
        <h2 className={styles.title} dir="auto">
          {item.title}
        </h2>
      </div>

      <div className={styles.resource}>
        <div className={styles.thumb}>
          <Thumb coverUrl={item.cover_url} height={96} decorative />
        </div>
        <div className={styles.about}>
          <span className={styles.chip}>{t(`contributions:kind.${item.kind}`)}</span>
          <span className={styles.url} dir="ltr">
            {item.url}
          </span>
          {href ? (
            <a className={styles.open} href={href} target="_blank" rel="noopener noreferrer nofollow ugc">
              {t("detail.openLink")}
              <span className="visually-hidden"> {t("detail.opensNewTab")}</span>
            </a>
          ) : (
            <span className={styles.unsafe}>{t("detail.linkUnsafe")}</span>
          )}
        </div>
      </div>

      <div className={styles.reason}>
        <span className={styles.reasonLabel}>{t("detail.reasonLabel")}</span>
        <p className={styles.reasonText} dir="auto">
          {item.reason}
        </p>
      </div>

      <ChecksGrid checks={item.checks} />
      {item.possible_duplicate ? <DuplicateWarning duplicate={item.possible_duplicate} /> : null}
      <DecisionPanel flow={flow} />
    </section>
  );
}
