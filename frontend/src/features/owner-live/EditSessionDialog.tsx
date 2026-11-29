/** Edit dialog: the schedule form prefilled with the session; "Cancel session" hands over to the confirm dialog. */
import { useTranslation } from "react-i18next";
import { Button, Modal } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./Dialog.module.css";
import { ScheduleForm } from "./ScheduleForm";
import { changeBody, formFromSession } from "./scheduleForm";
import { submitErrors } from "./submitErrors";
import {
  useUpdateSession,
  type OwnerSession,
  type TopicOption,
} from "./useOwnerLive";

interface EditSessionDialogProps {
  slug: string;
  session: OwnerSession;
  topics: readonly TopicOption[];
  onClose: () => void;
  onCancelSession: () => void;
}

/** The edit dialog of one session. */
export function EditSessionDialog({
  slug,
  session,
  topics,
  onClose,
  onCancelSession,
}: EditSessionDialogProps) {
  const { t } = useTranslation("owner-live");
  const { lang } = useLanguage();
  const update = useUpdateSession(slug, session.slug);
  const initial = formFromSession(session, lang);
  return (
    <Modal open onClose={onClose} title={t("edit.title")}>
      <div className={styles.body}>
        <ScheduleForm
          initial={initial}
          topics={topics}
          submitLabel={t("form.saveChanges")}
          pendingLabel={t("form.saving")}
          pending={update.isPending}
          errors={update.isError ? submitErrors(update.error) : null}
          onSubmit={(values) => {
            const body = changeBody(values, initial);
            if (body === null) onClose();
            else update.mutate(body, { onSuccess: onClose });
          }}
          extra={
            <Button size="md" variant="danger-text" onClick={onCancelSession}>
              {t("cancel.action")}
            </Button>
          }
        />
      </div>
    </Modal>
  );
}
