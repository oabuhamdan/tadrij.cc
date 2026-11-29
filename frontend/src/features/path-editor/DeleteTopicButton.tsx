/** "Delete this topic" with a confirm dialog; the server's refusals (followers, progress, contributions) show as clear text in the dialog. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, Modal } from "../../design-system";
import styles from "./DeleteTopicButton.module.css";
import { topicErrorKey } from "./topicErrors";
import { useDeleteTopic } from "./useTopicWrites";

interface DeleteTopicButtonProps {
  slug: string;
  topicSlug: string;
  title: string;
  onDeleted: () => void;
}

export function DeleteTopicButton({ slug, topicSlug, title, onDeleted }: DeleteTopicButtonProps) {
  const { t } = useTranslation("path-editor");
  const [open, setOpen] = useState(false);
  const remove = useDeleteTopic(slug, topicSlug);

  function close(): void {
    remove.reset();
    setOpen(false);
  }

  return (
    <>
      <Button variant="danger-text" size="md" onClick={() => { setOpen(true); }}>
        {t("topic.delete")}
      </Button>
      <Modal open={open} onClose={close} title={t("topic.confirmTitle", { title })}>
        <div className={styles.body}>
          <p className={styles.text}>{t("topic.confirmBody")}</p>
          {remove.isError ? (
            <p role="alert" className={styles.error}>
              {t(topicErrorKey(remove.error))}
            </p>
          ) : null}
          <div className={styles.actions}>
            <Button
              variant="danger-text"
              size="md"
              disabled={remove.isPending}
              onClick={() => {
                remove.mutate(undefined, { onSuccess: () => { close(); onDeleted(); } });
              }}
            >
              {t("topic.confirm")}
            </Button>
            <Button variant="secondary" size="md" onClick={close}>
              {t("topic.cancel")}
            </Button>
          </div>
        </div>
      </Modal>
    </>
  );
}
