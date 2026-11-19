/**
 * The contact form: controlled fields, browser checks, one send at a time. Text typed is kept on
 * every failure; the sender's language goes along so the team can answer in it.
 */
import { useEffect, useRef, useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { ApiError } from "../../api/ApiError";
import { Alert, Button, Field } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useViewer } from "../../app/shell";
import styles from "./Contact.module.css";
import { useSendContactMessage, CONTACT_SUBJECTS, DEFAULT_SUBJECT, type ContactSubject } from "./useSendContactMessage";
import {
  EMAIL_MAX,
  MESSAGE_MAX,
  NAME_MAX,
  errorKeyForReason,
  validateContactMessage,
  type ContactField,
  type FieldErrors,
} from "./validateContactMessage";

const FIELDS: readonly ContactField[] = ["name", "email", "message"];

/** The subject `?subject=` names, when it is one of the four; otherwise the first. */
function initialSubject(param: string | null): ContactSubject {
  return CONTACT_SUBJECTS.find((subject) => subject === param) ?? DEFAULT_SUBJECT;
}

/** What a failed send tells the person (the alert above the button). */
function failureKey(error: unknown): "rateLimited" | "unavailable" | "generic" {
  if (error instanceof ApiError && error.status === 429) return "rateLimited";
  if (error instanceof ApiError && error.status === 503) return "unavailable";
  return "generic";
}

/** The field errors a 422 names, or `null` when none of them belongs to a field here. */
function serverFieldErrors(error: unknown): FieldErrors | null {
  if (!(error instanceof ApiError) || error.status !== 422) return null;
  const errors: FieldErrors = {};
  for (const field of FIELDS) {
    const key = errorKeyForReason(field, error.fields[field] ?? "");
    if (key) errors[field] = key;
  }
  return Object.keys(errors).length > 0 ? errors : null;
}

interface ContactFormProps {
  onSent: () => void;
  /** After "Send another message" the name field takes focus. */
  focusNameOnMount: boolean;
}

export function ContactForm({ onSent, focusNameOnMount }: ContactFormProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const { viewer } = useViewer();
  const [searchParams] = useSearchParams();
  const send = useSendContactMessage();
  const form = useRef<HTMLFormElement>(null);

  // `null` means "not typed yet", so a signed-in name fills in until the person edits it.
  const [typedName, setTypedName] = useState<string | null>(null);
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState<ContactSubject>(() => initialSubject(searchParams.get("subject")));
  const [message, setMessage] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const name = typedName ?? viewer?.display_name ?? "";

  useEffect(() => {
    if (focusNameOnMount) form.current?.querySelector<HTMLElement>("[name=name]")?.focus();
  }, [focusNameOnMount]);

  function focusFirst(found: FieldErrors): void {
    const first = FIELDS.find((field) => found[field]);
    if (first) form.current?.querySelector<HTMLElement>(`[name=${first}]`)?.focus();
  }

  function submit(event: SubmitEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (send.isPending) return;
    const found = validateContactMessage({ name, email, message });
    setErrors(found);
    if (Object.keys(found).length > 0) {
      focusFirst(found);
      return;
    }
    send.mutate(
      { name: name.trim(), email: email.trim(), subject, message: message.trim(), language: lang },
      {
        onSuccess: onSent,
        onError: (error) => {
          const fromServer = serverFieldErrors(error);
          if (!fromServer) return;
          setErrors(fromServer);
          focusFirst(fromServer);
        },
      },
    );
  }

  const errorText = (field: ContactField): string | undefined => {
    const key = errors[field];
    return key ? t(`contact:errors.${key}`) : undefined;
  };
  const failure = send.isError && !serverFieldErrors(send.error) ? failureKey(send.error) : null;

  return (
    <form ref={form} noValidate onSubmit={submit} className={styles.form}>
      <div className={styles.pair}>
        <Field
          name="name"
          label={t("contact:form.name")}
          required
          autoComplete="name"
          maxLength={NAME_MAX}
          value={name}
          onChange={(event) => setTypedName(event.target.value)}
          error={errorText("name")}
        />
        <Field
          name="email"
          type="email"
          dir="ltr"
          inputMode="email"
          autoComplete="email"
          label={t("contact:form.email")}
          placeholder={t("contact:form.emailPlaceholder")}
          required
          maxLength={EMAIL_MAX}
          className={styles.email}
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          error={errorText("email")}
        />
      </div>
      <Field
        as="select"
        name="subject"
        label={t("contact:form.subject")}
        required
        value={subject}
        onChange={(event) => setSubject(initialSubject(event.target.value))}
      >
        {CONTACT_SUBJECTS.map((value) => (
          <option key={value} value={value}>
            {t(`contact:subjects.${value}`)}
          </option>
        ))}
      </Field>
      <Field
        as="textarea"
        name="message"
        rows={6}
        label={t("contact:form.message")}
        required
        maxLength={MESSAGE_MAX}
        value={message}
        onChange={(event) => setMessage(event.target.value)}
        error={errorText("message")}
      />
      {failure ? (
        <Alert tone="error" title={t(failure === "rateLimited" ? "contact:errors.rateLimitedTitle" : "contact:errors.unavailableTitle")}>
          {t(`contact:errors.${failure}`)}
        </Alert>
      ) : null}
      <Button
        type="submit"
        className={styles.submit}
        aria-disabled={send.isPending || undefined}
      >
        {send.isPending ? t("contact:form.sending") : t("contact:form.send")}
      </Button>
      <p className={styles.note}>{t("contact:form.note")}</p>
    </form>
  );
}
