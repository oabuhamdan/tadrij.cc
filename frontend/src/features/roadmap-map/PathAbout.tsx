/** Phone only (design M02): what the desktop header holds besides the title, shown below the map so the map fills the first screen. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import type { PathMapData } from "./mapTypes";
import headerStyles from "./PathHeader.module.css";
import styles from "./PathAbout.module.css";
import { PathLinks } from "./PathLinks";
import { formatReviewDate } from "./reviewDate";
import { SignUpBanner } from "./SignUpBanner";

export function PathAbout({
  path,
  signedIn,
  missingCount,
  onOpenMissing,
}: {
  path: PathMapData;
  signedIn: boolean;
  /** English-only resources of the path; the link shows only above zero. */
  missingCount: number;
  onOpenMissing: () => void;
}) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const summary = useLocalized(path.summary);
  const ownerName = useLocalized(path.owner?.name ?? { ar: "", en: "" });
  const reviewed = path.last_reviewed_on
    ? formatReviewDate(path.last_reviewed_on, lang)
    : null;

  return (
    <section className={styles.about}>
      <p className={headerStyles.summary}>{summary}</p>
      {path.topic_count > 0 ? (
        <p className={headerStyles.count}>
          {t("roadmap-map:topics", { count: path.topic_count })}
        </p>
      ) : null}
      <PathLinks links={path.links} />
      {missingCount > 0 ? (
        <button type="button" className={styles.missing} onClick={onOpenMissing}>
          {t("roadmap-map:views.missing", { count: missingCount })}
        </button>
      ) : null}
      {path.owner ? (
        <div className={headerStyles.owner}>
          <Avatar
            name={ownerName}
            size={44}
            decorative
            portrait={path.owner.portrait ?? undefined}
            photoUrl={path.owner.photo_url}
          />
          <span className={headerStyles.ownerText}>
            <span className={headerStyles.ownerLabel}>
              {t("roadmap-map:curatedBy")}
            </span>
            <strong className={headerStyles.ownerName}>{ownerName}</strong>
            {reviewed ? (
              <span className={headerStyles.ownerLabel}>
                {t("roadmap-map:lastReview", { date: reviewed })}
              </span>
            ) : null}
          </span>
        </div>
      ) : null}
      {signedIn ? null : <SignUpBanner />}
    </section>
  );
}
