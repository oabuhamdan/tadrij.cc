/** The dark header of O03: readiness ring, publish state, path title, publish button and the four stats. */
import { useTranslation } from "react-i18next";
import { Alert } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { EditorStats } from "./EditorStats";
import styles from "./EditorHeader.module.css";
import { PublishButton } from "./PublishButton";
import { ReadinessRing } from "./ReadinessRing";
import { SaveChip } from "./SaveChip";
import type { EditorOverview } from "./usePathEditor";

interface EditorHeaderProps {
  overview: EditorOverview;
  publishing: boolean;
  publishFailed: boolean;
  onPublish: () => void;
}

export function EditorHeader({ overview, publishing, publishFailed, onPublish }: EditorHeaderProps) {
  const { t } = useTranslation("path-editor");
  const title = useLocalized(overview.title);
  return (
    <section className={styles.header} aria-labelledby="editor-title">
      <div className={styles.top}>
        <ReadinessRing percent={overview.readiness_percent} />
        <div className={styles.text}>
          <SaveChip unpublished={overview.has_unpublished_changes} publishedOn={overview.last_published_on} />
          <h1 id="editor-title" className={styles.title}>
            {title}
          </h1>
          <p className={styles.lead}>{t("header.lead")}</p>
        </div>
        <PublishButton live={overview.status === "live"} busy={publishing} onPublish={onPublish} />
      </div>
      {publishFailed ? <Alert tone="error" title={t("header.publishFailed")} /> : null}
      <EditorStats stats={overview.stats} />
    </section>
  );
}
