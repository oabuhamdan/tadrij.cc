/** Asks before revoking a token: a revoked token stops working at once and cannot be restored. */
import { useTranslation } from "react-i18next";
import { Alert, Button, Modal, useToast } from "../../design-system";
import styles from "./AiPathsPage.module.css";
import { type AiToken, useRevokeToken } from "./useAiTokens";

interface Props {
  /** The token to revoke, or null while closed. */
  token: AiToken | null;
  onClose: () => void;
}

/** The confirmation dialog; a toast confirms and a failure stays in the dialog. */
export function RevokeModal({ token, onClose }: Props) {
  const { t } = useTranslation("ai-paths");
  return (
    <Modal open={token !== null} onClose={onClose} title={t("tokens.revoke.title")}>
      {token ? <RevokeBody token={token} onClose={onClose} /> : null}
    </Modal>
  );
}

function RevokeBody({ token, onClose }: { token: AiToken; onClose: () => void }) {
  const { t } = useTranslation("ai-paths");
  const toast = useToast();
  const revoke = useRevokeToken();
  const confirm = () => {
    revoke.mutate(token.id, {
      onSuccess: () => {
        toast.show({ message: t("tokens.revoke.done", { label: token.label }) });
        onClose();
      },
    });
  };
  return (
    <div className={styles.form}>
      <p className={styles.lead}>{t("tokens.revoke.body", { label: token.label, prefix: token.prefix })}</p>
      {revoke.isError ? <Alert tone="error" title={t("tokens.errors.revoke")} /> : null}
      <div className={styles.actions}>
        <Button variant="secondary" onClick={onClose}>
          {t("tokens.cancel")}
        </Button>
        <Button variant="danger-text" onClick={confirm} disabled={revoke.isPending}>
          {t("tokens.revoke.confirm")}
        </Button>
      </div>
    </div>
  );
}
