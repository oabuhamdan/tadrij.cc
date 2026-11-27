/** The header chip: "Unpublished changes" or "Published", with the last publish date; a live region so a publish is announced. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { formatReviewDate } from "../roadmap-map/reviewDate";
import styles from "./SaveChip.module.css";

interface SaveChipProps {
  unpublished: boolean;
  /** `YYYY-MM-DD` of the last publish, null before the first. */
  publishedOn: string | null;
}

export function SaveChip({ unpublished, publishedOn }: SaveChipProps) {
  const { t } = useTranslation("path-editor");
  const { lang } = useLanguage();
  const date = publishedOn ? formatReviewDate(publishedOn, lang) : null;
  return (
    <span role="status" className={styles.row}>
      <span className={unpublished ? styles.unpublished : styles.published}>
        {unpublished ? t("save.unpublished") : t("save.published")}
      </span>
      <span className={styles.date}>{date ? t("save.lastPublished", { date }) : t("save.neverPublished")}</span>
    </span>
  );
}
