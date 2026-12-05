/** Shows a freshly issued token secret once: read-only, left-to-right, with a copy button. Closing drops it. */
import { useRef } from "react";
import { useTranslation } from "react-i18next";
import { Alert, Button, Modal, useToast } from "../../design-system";
import { useCopy } from "../share/useCopy";
import styles from "./AiPathsPage.module.css";

interface Props {
  /** The secret, or null while the dialog is closed; it lives only in the page's state. */
  secret: string | null;
  onClose: () => void;
}

/** The dialog; with no secret nothing is rendered inside it. */
export function SecretModal({ secret, onClose }: Props) {
  const { t } = useTranslation("ai-paths");
  return (
    <Modal open={secret !== null} onClose={onClose} title={t("tokens.secret.title")}>
      {secret !== null ? <SecretBody secret={secret} onClose={onClose} /> : null}
    </Modal>
  );
}

function SecretBody({ secret, onClose }: { secret: string; onClose: () => void }) {
  const { t } = useTranslation("ai-paths");
  const toast = useToast();
  const { copy } = useCopy();
  const input = useRef<HTMLInputElement>(null);
  const onCopy = async () => {
    if (await copy(secret)) toast.show({ message: t("tokens.secret.copied") });
    else input.current?.select();
  };
  return (
    <div className={styles.form}>
      <Alert tone="warning" title={t("tokens.secret.warning")} />
      <div className={styles.address}>
        <label className={styles.addressLabel}>
          <span className={styles.name}>{t("tokens.secret.label")}</span>
          <input ref={input} className={styles.addressInput} dir="ltr" readOnly value={secret} onFocus={(event) => event.currentTarget.select()} />
        </label>
        <button type="button" className={styles.copy} onClick={() => void onCopy()}>
          {t("connect.copyButton")}
        </button>
      </div>
      <div className={styles.actions}>
        <Button onClick={onClose}>{t("tokens.secret.done")}</Button>
      </div>
    </div>
  );
}
