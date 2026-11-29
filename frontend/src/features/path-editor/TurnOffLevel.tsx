/** Confirm dialog for turning an offered level off: names how many resources go with it, and shows the server's refusal (deeper level, progress, contributions) as clear text. */
import { useTranslation } from "react-i18next";
import { Button, Modal } from "../../design-system";
import styles from "./DeleteTopicButton.module.css";
import { levelErrorKey } from "./levelErrors";
import { resourcesLost, type LevelEdit } from "./levelRules";
import { useDeleteLevel } from "./useTopicEditor";

interface TurnOffLevelProps {
  slug: string;
  topic: string;
  level: LevelEdit;
  /** The depth's display name, for the dialog title. */
  name: string;
  open: boolean;
  onClose: () => void;
}

export function TurnOffLevel({ slug, topic, level, name, open, onClose }: TurnOffLevelProps) {
  const { t } = useTranslation("path-editor");
  const remove = useDeleteLevel(slug, topic, level.depth);
  const lost = resourcesLost(level);

  function close(): void {
    remove.reset();
    onClose();
  }

  return (
    <Modal open={open} onClose={close} title={t("level.turnOff.title", { name })}>
      <div className={styles.body}>
        <p className={styles.text}>{t("level.turnOff.body", { count: lost })}</p>
        {remove.isError ? (
          <p role="alert" className={styles.error}>
            {t(levelErrorKey(remove.error))}
          </p>
        ) : null}
        <div className={styles.actions}>
          <Button
            variant="danger-text"
            size="md"
            disabled={remove.isPending}
            onClick={() => {
              remove.mutate(undefined, { onSuccess: close });
            }}
          >
            {t("level.turnOff.confirm")}
          </Button>
          <Button variant="secondary" size="md" onClick={close}>
            {t("level.turnOff.keep")}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
