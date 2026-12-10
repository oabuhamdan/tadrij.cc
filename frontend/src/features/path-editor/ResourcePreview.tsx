/** "How a student sees it": the visitor's own resource card fed from the draft, so the preview cannot drift from the real page. The details start open. */
import { useTranslation } from "react-i18next";
import { ResourceCard } from "../roadmap-map/ResourceCard";
import styles from "./ResourcePreview.module.css";
import { previewOf, type ResourceDraft } from "./resourceRules";

export function ResourcePreview({ draft }: { draft: ResourceDraft }) {
  const { t } = useTranslation("path-editor");
  return (
    <aside className={styles.preview} aria-label={t("resource.preview.title")}>
      <strong className={styles.title}>{t("resource.preview.title")}</strong>
      <ul className={styles.list}>
        <ResourceCard resource={previewOf(draft)} defaultOpen badgeLink={false} />
      </ul>
    </aside>
  );
}
