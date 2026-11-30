/** "Ask for changes" (A04): a required note of 1 to 500 characters for the trainer; the server's refusal is shown in the dialog. */
import { useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Alert, Button, Field, Modal, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./ChangesDialog.module.css";
import type { AdminCourse } from "./useAdminCourses";
import { useCourseDecision } from "./useCourseDecision";

export const NOTE_MAX = 500;

interface ChangesDialogProps {
  course: AdminCourse;
  open: boolean;
  onClose: () => void;
}

/** Modal asking the admin for the note that sends a waiting course back to draft. */
export function ChangesDialog({ course, open, onClose }: ChangesDialogProps) {
  const { t } = useTranslation("admin-courses");
  const { lang } = useLanguage();
  return (
    <Modal open={open} onClose={onClose} title={t("changes.title", { title: course.title[lang] })}>
      <NoteForm course={course} onClose={onClose} />
    </Modal>
  );
}

/** Mounted only while the dialog is open, so the note starts empty each time. */
function NoteForm({ course, onClose }: Omit<ChangesDialogProps, "open">) {
  const { t } = useTranslation("admin-courses");
  const toast = useToast();
  const send = useCourseDecision(course.slug);
  const [note, setNote] = useState("");
  const [missing, setMissing] = useState(false);

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (send.isPending) return;
    const text = note.trim();
    setMissing(text.length === 0);
    if (text.length === 0) return;
    send.mutate(
      { kind: "changes", note: text },
      {
        onSuccess: () => {
          onClose();
          toast.show({ message: t("toast.sentBack") });
        },
      },
    );
  };

  const failure = send.error instanceof ApiError && send.error.message ? send.error.message : send.isError ? t("failed") : null;
  return (
    <form noValidate onSubmit={submit} className={styles.form}>
      <Field
        as="textarea"
        name="note"
        rows={4}
        label={t("changes.note")}
        aria-required="true"
        maxLength={NOTE_MAX}
        value={note}
        onChange={(event) => {
          setNote(event.target.value);
        }}
        error={missing ? t("changes.required") : undefined}
        hint={t("changes.counter", { count: note.length, max: NOTE_MAX })}
      />
      {failure ? <Alert tone="error" title={failure} /> : null}
      <div className={styles.actions}>
        <Button type="submit" size="md" aria-disabled={send.isPending || undefined}>
          {send.isPending ? t("changes.sending") : t("changes.send")}
        </Button>
        <Button type="button" variant="secondary" size="md" onClick={onClose}>
          {t("changes.cancel")}
        </Button>
      </div>
    </form>
  );
}
