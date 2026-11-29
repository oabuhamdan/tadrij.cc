/** "Delete resource" with a confirm dialog; students lose the resource at once, so it asks first. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, Modal } from "../../design-system";
import styles from "./DeleteTopicButton.module.css";
import type { Depth } from "./levelRules";
import { resourceErrorKey } from "./resourceErrors";
import { useDeleteResource } from "./useResourceWrites";

interface DeleteResourceButtonProps {
  slug: string;
  topic: string;
  depth: Depth;
  id: number;
  title: string;
}

export function DeleteResourceButton({ slug, topic, depth, id, title }: DeleteResourceButtonProps) {
  const { t } = useTranslation("path-editor");
  const [open, setOpen] = useState(false);
  const remove = useDeleteResource(slug, topic, depth, id);

  function close(): void {
    remove.reset();
    setOpen(false);
  }

  return (
    <>
      <Button variant="danger-text" size="md" onClick={() => { setOpen(true); }}>
        {t("resource.delete.button")}
      </Button>
      <Modal open={open} onClose={close} title={t("resource.delete.title", { title })}>
        <div className={styles.body}>
          <p className={styles.text}>{t("resource.delete.body")}</p>
          {remove.isError ? (
            <p role="alert" className={styles.error}>
              {t(resourceErrorKey(remove.error))}
            </p>
          ) : null}
          <div className={styles.actions}>
            <Button
              variant="danger-text"
              size="md"
              disabled={remove.isPending}
              onClick={() => { remove.mutate(undefined, { onSuccess: close }); }}
            >
              {t("resource.delete.confirm")}
            </Button>
            <Button variant="secondary" size="md" onClick={close}>
              {t("resource.delete.keep")}
            </Button>
          </div>
        </div>
      </Modal>
    </>
  );
}
