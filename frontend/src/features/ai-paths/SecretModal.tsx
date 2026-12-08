/** Shows a freshly issued token secret once: read-only, left-to-right, with a copy button. Closing drops it. */
import { useRef } from "react";
import { useTranslation } from "react-i18next";
import { Alert, Button, Modal, useToast } from "../../design-system";
import { useCopy } from "../share/useCopy";
import { type Scope, scopeName } from "./scopes";
import styles from "./AiPathsPage.module.css";

interface Props {
  /** The secret and the scopes it was issued with, or null while the dialog is closed; it lives only in the page's state. */
  issued: { secret: string; scopes: Scope[] } | null;
  onClose: () => void;
}

/** The dialog; with no secret nothing is rendered inside it. */
export function SecretModal({ issued, onClose }: Props) {
  const { t } = useTranslation("ai-paths");
  return (
    <Modal open={issued !== null} onClose={onClose} title={t("tokens.secret.title")}>
      {issued !== null ? <SecretBody secret={issued.secret} scopes={issued.scopes} onClose={onClose} /> : null}
    </Modal>
  );
}

function SecretBody({ secret, scopes, onClose }: { secret: string; scopes: Scope[]; onClose: () => void }) {
  const { t } = useTranslation("ai-paths");
  const toast = useToast();
  const { copy } = useCopy();
  const input = useRef<HTMLInputElement>(null);
  const onCopy = async () => {
    if (await copy(secret)) toast.show({ message: t("tokens.secret.copied") });
    else input.current?.select();
  };
  const allowed = scopes.map((scope) => t(`scopes.${scopeName(scope)}.sentence`)).join(t("scopes.joiner"));
  return (
    <div className={styles.form}>
      <Alert tone="warning" title={t("tokens.secret.warning")} />
      <p className={styles.meta}>{t("tokens.secret.scopes", { allowed })}</p>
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
