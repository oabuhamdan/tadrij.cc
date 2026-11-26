/** The "Invite a trainer" dialog (A02, note n_A02): an email, an optional profile to link, the server's reasons inline. */
import { useRef, useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, errorKey, fieldErrorKey } from "../../api/ApiError";
import { Alert, Button, Field, Modal, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { INVITE_EMAIL_MAX, inviteEmailProblem } from "./inviteEmail";
import styles from "./InviteTrainerModal.module.css";
import { useInviteTrainer } from "./useInviteTrainer";
import { useTrainerProfileOptions } from "./useTrainerProfileOptions";

const SERVER_CODES = ["already_trainer", "trainer_profile_taken", "mail_unavailable", "trainer_not_found"];

export function InviteTrainerModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { t } = useTranslation();
  return (
    <Modal open={open} onClose={onClose} title={t("admin-users:invite.title")}>
      <InviteForm onClose={onClose} />
    </Modal>
  );
}

/** Rendered only while the dialog is open, so it starts empty each time. */
function InviteForm({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const toast = useToast();
  const form = useRef<HTMLFormElement>(null);
  const [email, setEmail] = useState("");
  const [slug, setSlug] = useState("");
  const [emailReason, setEmailReason] = useState<string | null>(null);
  const options = useTrainerProfileOptions(true);
  const invite = useInviteTrainer();

  const focusEmail = () => form.current?.querySelector<HTMLElement>("[name=email]")?.focus();

  function submit(event: SubmitEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (invite.isPending) return;
    const problem = inviteEmailProblem(email);
    setEmailReason(problem);
    if (problem) {
      focusEmail();
      return;
    }
    invite.mutate(
      { email: email.trim(), trainer_slug: slug === "" ? null : slug },
      {
        onSuccess: (sent) => {
          onClose();
          toast.show({ message: t("admin-users:invite.sent", { email: sent.email }) });
        },
        onError: (error) => {
          const reason = error instanceof ApiError ? error.fields.email : undefined;
          if (reason) {
            setEmailReason(reason);
            focusEmail();
          }
        },
      },
    );
  }

  const error = invite.error;
  const fieldReason = emailReason ?? (error instanceof ApiError ? (error.fields.email ?? null) : null);
  const failure =
    error && !(error instanceof ApiError && error.fields.email)
      ? error instanceof ApiError && SERVER_CODES.includes(error.code)
        ? t(`admin-users:invite.error.${error.code}`)
        : t(errorKey(error))
      : null;

  return (
    <form ref={form} noValidate onSubmit={submit} className={styles.form}>
      <Field
        name="email"
        type="email"
        dir="ltr"
        inputMode="email"
        autoComplete="off"
        label={t("admin-users:invite.email")}
        hint={t("admin-users:invite.emailHint")}
        required
        maxLength={INVITE_EMAIL_MAX}
        className={styles.email}
        value={email}
        onChange={(event) => {
          setEmail(event.target.value);
          setEmailReason(null);
        }}
        error={fieldReason ? t(fieldErrorKey(fieldReason)) : undefined}
      />
      <Field
        as="select"
        name="trainer_slug"
        label={t("admin-users:invite.profile")}
        hint={t("admin-users:invite.profileHint")}
        disabled={options.isPending || options.isError}
        value={slug}
        onChange={(event) => setSlug(event.target.value)}
      >
        <option value="">{t("admin-users:invite.noProfile")}</option>
        {options.data?.map((profile) => (
          <option key={profile.slug} value={profile.slug}>
            {profile.name[lang]}
          </option>
        ))}
      </Field>
      {options.isError ? (
        <div className={styles.retry}>
          <span role="status">{t("admin-users:invite.profilesError")}</span>
          <Button type="button" size="sm" variant="secondary" onClick={() => void options.refetch()}>
            {t("design-system:retry")}
          </Button>
        </div>
      ) : null}
      {failure ? <Alert tone="error" title={failure} /> : null}
      <div className={styles.actions}>
        <Button type="submit" aria-busy={invite.isPending} aria-disabled={invite.isPending || undefined}>
          {invite.isPending ? t("admin-users:invite.sending") : t("admin-users:invite.send")}
        </Button>
        <Button type="button" variant="secondary" onClick={onClose}>
          {t("admin-users:roles.cancel")}
        </Button>
      </div>
    </form>
  );
}
