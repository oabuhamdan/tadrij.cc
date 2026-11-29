/** "How the student sees it": the top of the path map with the buttons in order, the first one filled (design note O03). */
import { useTranslation } from "react-i18next";
import { useLocalized, type Localized } from "../../i18n/localized";
import { kindClass, MONOGRAM } from "./linkKinds";
import type { LinkDraft } from "./linkRules";
import styles from "./LinksPreview.module.css";

function PreviewButton({
  link,
  primary,
}: {
  link: LinkDraft;
  primary: boolean;
}) {
  const { t } = useTranslation("path-editor");
  const label = useLocalized(link.label).trim();
  return (
    <li
      className={`${styles.button} ${kindClass(link.kind)} ${primary ? styles.primary : ""}`}
    >
      <span className={styles.dot} aria-hidden="true">
        {MONOGRAM[link.kind]}
      </span>
      <span dir="auto">{label || t("links.noLabel")}</span>
    </li>
  );
}

export function LinksPreview({
  title,
  links,
}: {
  title: Localized;
  links: readonly LinkDraft[];
}) {
  const { t } = useTranslation("path-editor");
  const pathTitle = useLocalized(title);
  return (
    <div className={styles.preview}>
      <span className={styles.caption}>{t("links.preview")}</span>
      <strong className={styles.title}>{pathTitle}</strong>
      <ul className={styles.list} aria-label={t("links.previewList")}>
        {links.map((link, index) => (
          // The list has no ids and rows are previews only, so the index is the key.
          <PreviewButton key={index} link={link} primary={index === 0} />
        ))}
      </ul>
    </div>
  );
}
