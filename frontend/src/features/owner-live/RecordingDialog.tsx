/** Add, replace or remove the recording link of an ended session; removing asks for a confirm inside the same dialog. */
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Alert, Button, Field, Modal, useToast } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./Dialog.module.css";
import { recordingErrorKey } from "./recordingErrors";
import {
  useClearRecording,
  useSetRecording,
  type OwnerSession,
} from "./useOwnerLive";

interface RecordingDialogProps {
  slug: string;
  session: OwnerSession;
  onClose: () => void;
}

/** The dialog of the "Add recording" / "Replace recording" action. */
export function RecordingDialog({
  slug,
  session,
  onClose,
}: RecordingDialogProps) {
  const { t } = useTranslation("owner-live");
  const toast = useToast();
  const title = useLocalized(session.title);
  const hasRecording = session.recording_url !== null;
  const [url, setUrl] = useState(session.recording_url ?? "");
  const [empty, setEmpty] = useState(false);
  const [confirmingRemove, setConfirmingRemove] = useState(false);
  const save = useSetRecording(slug, session.slug);
  const clear = useClearRecording(slug, session.slug);

  const done = (message: string) => () => {
    toast.show({ message });
    onClose();
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const link = url.trim();
    setEmpty(link === "");
    if (link === "") return;
    save.mutate(link, { onSuccess: done(t("recording.saved")) });
  };

  if (confirmingRemove) {
    return (
      <Modal
        open
        onClose={() => {
          setConfirmingRemove(false);
        }}
        title={t("recording.removeTitle")}
      >
        <div className={styles.body}>
          <p className={styles.text}>{t("recording.removeBody", { title })}</p>
          {clear.isError ? (
            <Alert tone="error" title={t(recordingErrorKey(clear.error))} />
          ) : null}
          <div className={styles.actions}>
            <Button
              size="md"
              variant="secondary"
              onClick={() => {
                setConfirmingRemove(false);
              }}
            >
              {t("recording.keep")}
            </Button>
            <Button
              size="md"
              variant="danger-text"
              disabled={clear.isPending}
              onClick={() => {
                clear.mutate(undefined, {
                  onSuccess: done(t("recording.removed")),
                });
              }}
            >
              {clear.isPending
                ? t("recording.removing")
                : t("recording.removeConfirm")}
            </Button>
          </div>
        </div>
      </Modal>
    );
  }

  const error = empty
    ? t("recording.required")
    : save.isError
      ? t(recordingErrorKey(save.error))
      : undefined;
  return (
    <Modal
      open
      onClose={onClose}
      title={t(hasRecording ? "recording.replaceTitle" : "recording.addTitle")}
    >
      <form className={styles.body} onSubmit={submit} noValidate>
        <p className={styles.text} dir="auto">
          {title}
        </p>
        <Field
          type="url"
          dir="ltr"
          label={t("recording.field")}
          hint={t("recording.hint")}
          placeholder="https://"
          maxLength={2048}
          required
          value={url}
          error={error}
          onChange={(event) => {
            setUrl(event.target.value);
            setEmpty(false);
          }}
        />
        <div className={styles.actions}>
          {hasRecording ? (
            <Button
              size="md"
              variant="danger-text"
              onClick={() => {
                setConfirmingRemove(true);
              }}
            >
              {t("recording.remove")}
            </Button>
          ) : null}
          <Button size="md" type="submit" disabled={save.isPending}>
            {save.isPending ? t("recording.saving") : t("recording.save")}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
