/** "Publish changes": disabled with a hint for a path that is not live (status moves belong to the admin). */
import { useId } from "react";
import { useTranslation } from "react-i18next";
import styles from "./PublishButton.module.css";

interface PublishButtonProps {
  live: boolean;
  busy: boolean;
  onPublish: () => void;
}

export function PublishButton({ live, busy, onPublish }: PublishButtonProps) {
  const { t } = useTranslation("path-editor");
  const hintId = useId();
  return (
    <div className={styles.wrap}>
      <button
        type="button"
        className={styles.button}
        disabled={!live || busy}
        aria-describedby={live ? undefined : hintId}
        onClick={onPublish}
      >
        {t("header.publish")}
      </button>
      {live ? null : (
        <p id={hintId} className={styles.hint}>
          {t("header.notLive")}
        </p>
      )}
    </div>
  );
}
