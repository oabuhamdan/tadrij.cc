/** Preview of feedback: toasts, the dialog, and the loading, empty and error states. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, EmptyState, ErrorState, LoadingState, Modal, useToast } from "../../design-system";
import styles from "./DesignPreview.module.css";
import { PreviewSection } from "./PreviewSection";

/** A plain toast and one with Undo; the count proves Undo runs its action. */
export function ToastsSection() {
  const { t } = useTranslation();
  const toast = useToast();
  const [undone, setUndone] = useState(0);
  return (
    <PreviewSection id="preview-toasts" title={t("design-preview:toasts.title")}>
      <div className={styles.row}>
        <Button
          size="md"
          variant="secondary"
          onClick={() => {
            toast.show({ message: t("design-preview:toasts.saved") });
          }}
        >
          {t("design-preview:toasts.show")}
        </Button>
        <Button
          size="md"
          variant="secondary"
          onClick={() => {
            toast.show({
              message: t("design-preview:toasts.target"),
              action: {
                onAction: () => {
                  setUndone((count) => count + 1);
                },
              },
            });
          }}
        >
          {t("design-preview:toasts.showUndo")}
        </Button>
        <span data-testid="undo-count">{t("design-preview:toasts.undone", { presses: undone })}</span>
      </div>
    </PreviewSection>
  );
}

/** A dialog with a button that raises a toast with Undo while the dialog stays open. */
export function ModalSection() {
  const { t } = useTranslation();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [undone, setUndone] = useState(0);
  const close = () => {
    setOpen(false);
  };
  return (
    <PreviewSection id="preview-modal" title={t("design-preview:modal.title")}>
      <div className={styles.row}>
        <Button
          size="md"
          variant="secondary"
          onClick={() => {
            setOpen(true);
          }}
        >
          {t("design-preview:modal.open")}
        </Button>
      </div>
      <Modal open={open} onClose={close} title={t("design-preview:modal.heading")}>
        <div className={styles.stack}>
          <p className={styles.bodyText}>{t("design-preview:modal.body")}</p>
          <Button
            size="md"
            variant="secondary"
            onClick={() => {
              toast.show({
                message: t("design-preview:modal.saved"),
                action: {
                  onAction: () => {
                    setUndone((count) => count + 1);
                  },
                },
              });
            }}
          >
            {t("design-preview:modal.save")}
          </Button>
          <span data-testid="modal-undo-count">{t("design-preview:toasts.undone", { presses: undone })}</span>
          <Button size="md" onClick={close}>
            {t("design-preview:modal.confirm")}
          </Button>
        </div>
      </Modal>
    </PreviewSection>
  );
}

/** The three generic states; "Try again" counts its presses. */
export function StatesSection() {
  const { t } = useTranslation();
  const [retries, setRetries] = useState(0);
  return (
    <PreviewSection id="preview-states" title={t("design-preview:states.title")}>
      <div className={styles.grid}>
        <div className={styles.panel}>
          <LoadingState />
        </div>
        <div className={styles.panel}>
          <EmptyState
            headingLevel={3}
            illustration="trail"
            title={t("design-preview:states.emptyTitle")}
            body={t("design-preview:states.emptyBody")}
            primaryAction={<Button size="md">{t("design-preview:states.emptyPrimary")}</Button>}
            secondaryAction={
              <Button size="md" variant="secondary">
                {t("design-preview:states.emptySecondary")}
              </Button>
            }
          />
        </div>
        <div className={styles.panel}>
          <ErrorState
            headingLevel={3}
            title={t("design-preview:states.errorTitle")}
            body={t("design-preview:states.errorBody")}
            onRetry={() => {
              setRetries((count) => count + 1);
            }}
            secondaryAction={
              <Button size="md" variant="secondary">
                {t("design-preview:states.errorSecondary")}
              </Button>
            }
          />
          <p className={styles.small} data-testid="retry-count">
            {t("design-preview:states.retries", { presses: retries })}
          </p>
        </div>
      </div>
    </PreviewSection>
  );
}
