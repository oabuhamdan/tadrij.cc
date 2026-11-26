/**
 * The inline form of "I edited it, resend": the row's own values prefilled, the same checks as
 * the submit form, per-field server errors, and an alert for a failure that belongs to no field
 * (409 not editable, waiting, generic). A success shows a toast and the row moves to In review.
 */
import { useRef, useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { Alert, Button, Field, useToast } from "../../design-system";
import styles from "./EditResendForm.module.css";
import { failureKey, serverFieldErrors } from "./submitErrors";
import type { MyContributionData } from "./statusGroup";
import {
  REASON_MAX,
  TITLE_MAX,
  URL_MAX,
  validateSuggestion,
  type SuggestionErrors,
  type SuggestionField,
} from "./suggestionRules";
import type { ContributionForm } from "./useSubmitContribution";
import { useResend } from "./useResend";

const FIELDS: readonly SuggestionField[] = ["title", "url", "reason"];
const KINDS: readonly ContributionForm["kind"][] = ["article", "video", "exercise", "book"];

interface EditResendFormProps {
  contribution: MyContributionData;
  onDone: () => void;
}

/** The kind the form starts on; a cheat sheet (owner-made, never awaiting changes) is not offered. */
function startingKind(kind: MyContributionData["kind"]): ContributionForm["kind"] {
  return KINDS.find((candidate) => candidate === kind) ?? "article";
}

export function EditResendForm({ contribution, onDone }: EditResendFormProps) {
  const { t } = useTranslation("contributions");
  const toast = useToast();
  const resend = useResend(contribution.id);
  const form = useRef<HTMLFormElement>(null);
  const [kind, setKind] = useState(startingKind(contribution.kind));
  const [title, setTitle] = useState(contribution.title);
  const [url, setUrl] = useState(contribution.url);
  const [reason, setReason] = useState(contribution.reason);
  const [errors, setErrors] = useState<SuggestionErrors>({});

  function focusFirst(found: SuggestionErrors): void {
    const first = FIELDS.find((field) => found[field]);
    if (first) form.current?.querySelector<HTMLElement>(`[name=${first}]`)?.focus();
  }

  function submit(event: SubmitEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (resend.isPending) return;
    const found = validateSuggestion({ title, url, reason });
    setErrors(found);
    if (Object.keys(found).length > 0) {
      focusFirst(found);
      return;
    }
    const edit = { kind, title: title.trim(), url: url.trim(), reason: reason.trim() };
    resend.mutate(edit, {
      onSuccess: () => {
        toast.show({ message: t("my.resendSent") });
        onDone();
      },
      onError: (error) => {
        const fromServer = serverFieldErrors(error);
        setErrors(fromServer ?? {});
        if (fromServer) focusFirst(fromServer);
      },
    });
  }

  const errorText = (field: SuggestionField): string | undefined => {
    const key = errors[field];
    return key ? t(`form.errors.${key}`) : undefined;
  };
  const failure = resend.isError && !serverFieldErrors(resend.error) ? failureKey(resend.error) : null;

  return (
    <form ref={form} noValidate onSubmit={submit} className={styles.form} aria-label={t("my.edit.heading")}>
      <Field as="select" name="kind" label={t("form.kind")} value={kind} onChange={(event) => { setKind(event.target.value as ContributionForm["kind"]); }}>
        {KINDS.map((value) => (
          <option key={value} value={value}>
            {t(`kind.${value}`)}
          </option>
        ))}
      </Field>
      <Field
        name="title"
        label={t("form.title")}
        aria-required="true"
        maxLength={TITLE_MAX + 40}
        value={title}
        onChange={(event) => { setTitle(event.target.value); }}
        error={errorText("title")}
      />
      <Field
        name="url"
        type="url"
        dir="ltr"
        inputMode="url"
        autoComplete="off"
        label={t("form.url")}
        aria-required="true"
        maxLength={URL_MAX + 100}
        value={url}
        onChange={(event) => { setUrl(event.target.value); }}
        error={errorText("url")}
      />
      <Field
        as="textarea"
        name="reason"
        rows={3}
        label={t("form.reason")}
        aria-required="true"
        value={reason}
        onChange={(event) => { setReason(event.target.value); }}
        error={errorText("reason")}
        hint={t("form.counter", { count: reason.length, max: REASON_MAX })}
      />
      {failure ? (
        <Alert tone={failure === "generic" ? "error" : "warning"} title={t(`form.failure.${failure}.title`)}>
          {t(`form.failure.${failure}.body`)}
        </Alert>
      ) : null}
      <div className={styles.actions}>
        <Button type="submit" size="md" aria-disabled={resend.isPending || undefined}>
          {resend.isPending ? t("form.sending") : t("my.edit.send")}
        </Button>
        <Button type="button" variant="secondary" size="md" onClick={onDone}>
          {t("my.edit.cancel")}
        </Button>
      </div>
    </form>
  );
}
