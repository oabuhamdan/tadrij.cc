/** Asks before a session is deleted (with its registrations); the shared `Modal` traps focus and closes on Escape. */
import { useTranslation } from "react-i18next";
import { Alert, Button, Modal } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./Dialog.module.css";
import { submitErrors } from "./submitErrors";
import { useCancelSession, type OwnerSession } from "./useOwnerLive";

interface CancelSessionDialogProps {
  slug: string;
  session: OwnerSession;
  onKeep: () => void;
  /** Called after the session is gone. */
  onCancelled: () => void;
}

/** The confirm dialog before a session is cancelled. */
export function CancelSessionDialog({
  slug,
  session,
  onKeep,
  onCancelled,
}: CancelSessionDialogProps) {
  const { t } = useTranslation("owner-live");
  const title = useLocalized(session.title);
  const cancel = useCancelSession(slug, session.slug);
  const general = cancel.isError ? submitErrors(cancel.error).general : null;
  return (
    <Modal open onClose={onKeep} title={t("cancel.title")}>
      <div className={styles.body}>
        <p className={styles.text}>{t("cancel.body", { title })}</p>
        {general ? <Alert tone="error" title={t(general)} /> : null}
        <div className={styles.actions}>
          <Button size="md" variant="secondary" onClick={onKeep}>
            {t("cancel.keep")}
          </Button>
          <Button
            size="md"
            variant="danger-text"
            disabled={cancel.isPending}
            onClick={() => {
              cancel.mutate(undefined, { onSuccess: onCancelled });
            }}
          >
            {cancel.isPending ? t("cancel.confirming") : t("cancel.confirm")}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
