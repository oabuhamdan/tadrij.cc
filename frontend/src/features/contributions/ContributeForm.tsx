/**
 * The suggestion form (design `RoadmapMap` "اقترح مصدراً"): kind, title, link, why it helps.
 * Client checks mirror the server; server `fields` errors land on the same fields; what was
 * typed stays on every failure. Used inline in the topic panel and inside `ContributeDialog`.
 */
import { useRef, useState, type ReactNode, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Alert, Button, Field } from "../../design-system";
import styles from "./ContributeForm.module.css";
import {
  REASON_MAX,
  TITLE_MAX,
  URL_MAX,
  errorKeyForReason,
  validateSuggestion,
  type SuggestionErrors,
  type SuggestionField,
} from "./suggestionRules";
import {
  useSubmitContribution,
  type ContributionForm,
} from "./useSubmitContribution";

const FIELDS: readonly SuggestionField[] = ["title", "url", "reason"];
const KINDS: readonly ContributionForm["kind"][] = [
  "article",
  "video",
  "exercise",
  "book",
];

interface ContributeFormProps {
  pathSlug: string;
  topicSlug: string;
  /** Level 1 to 3. */
  depth: number;
  /** "Suggest a resource for <topic> · <level>". */
  heading: ReactNode;
  /** Name of the path owner who reviews, from the path data. */
  ownerName: string | null;
  /** Content above the fields (the dialog's topic and level selects). */
  picker?: ReactNode;
  onSent: () => void;
  onCancel: () => void;
}

/** The field errors a 422 or the 409 duplicate names; `null` when none belongs to a field. */
function serverFieldErrors(error: unknown): SuggestionErrors | null {
  if (
    !(error instanceof ApiError) ||
    (error.status !== 422 && error.status !== 409)
  )
    return null;
  const errors: SuggestionErrors = {};
  for (const field of FIELDS) {
    const reason = error.fields[field];
    const key = reason ? errorKeyForReason(field, reason) : undefined;
    if (key) errors[field] = key;
  }
  return Object.keys(errors).length > 0 ? errors : null;
}

/** The alert a failure without a field shows: too many open, waiting, or a generic failure. */
function failureKey(error: unknown): "tooManyOpen" | "rateLimited" | "generic" {
  if (error instanceof ApiError && error.code === "too_many_open")
    return "tooManyOpen";
  if (error instanceof ApiError && error.status === 429) return "rateLimited";
  return "generic";
}

export function ContributeForm(props: ContributeFormProps) {
  const {
    pathSlug,
    topicSlug,
    depth,
    heading,
    ownerName,
    picker,
    onSent,
    onCancel,
  } = props;
  const { t } = useTranslation("contributions");
  const send = useSubmitContribution();
  const form = useRef<HTMLFormElement>(null);
  const [kind, setKind] = useState<ContributionForm["kind"]>("article");
  const [title, setTitle] = useState("");
  const [url, setUrl] = useState("");
  const [reason, setReason] = useState("");
  const [errors, setErrors] = useState<SuggestionErrors>({});

  function focusFirst(found: SuggestionErrors): void {
    const first = FIELDS.find((field) => found[field]);
    if (first)
      form.current?.querySelector<HTMLElement>(`[name=${first}]`)?.focus();
  }

  function submit(event: SubmitEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (send.isPending) return;
    const found = validateSuggestion({ title, url, reason });
    setErrors(found);
    if (Object.keys(found).length > 0) {
      focusFirst(found);
      return;
    }
    send.mutate(
      {
        pathSlug,
        topicSlug,
        form: {
          kind,
          depth,
          title: title.trim(),
          url: url.trim(),
          reason: reason.trim(),
        },
      },
      {
        onSuccess: onSent,
        onError: (error) => {
          const fromServer = serverFieldErrors(error);
          setErrors(fromServer ?? {});
          if (fromServer) focusFirst(fromServer);
        },
      },
    );
  }

  const errorText = (field: SuggestionField): string | undefined => {
    const key = errors[field];
    return key ? t(`form.errors.${key}`) : undefined;
  };
  const failure =
    send.isError && !serverFieldErrors(send.error)
      ? failureKey(send.error)
      : null;

  return (
    <form ref={form} noValidate onSubmit={submit} className={styles.form}>
      <strong className={styles.heading}>{heading}</strong>
      {picker}
      <Field
        as="select"
        name="kind"
        label={t("form.kind")}
        value={kind}
        onChange={(event) =>
          setKind(event.target.value as ContributionForm["kind"])
        }
      >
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
        onChange={(event) => setTitle(event.target.value)}
        error={errorText("title")}
      />
      <Field
        name="url"
        type="url"
        dir="ltr"
        inputMode="url"
        autoComplete="off"
        label={t("form.url")}
        placeholder="https://"
        aria-required="true"
        className={styles.link}
        maxLength={URL_MAX + 100}
        value={url}
        onChange={(event) => setUrl(event.target.value)}
        error={errorText("url")}
      />
      <Field
        as="textarea"
        name="reason"
        rows={3}
        label={t("form.reason")}
        aria-required="true"
        value={reason}
        onChange={(event) => setReason(event.target.value)}
        error={errorText("reason")}
        hint={t("form.counter", { count: reason.length, max: REASON_MAX })}
      />
      {failure ? (
        <Alert
          tone={failure === "generic" ? "error" : "warning"}
          title={t(`form.failure.${failure}.title`)}
        >
          {t(`form.failure.${failure}.body`)}
        </Alert>
      ) : null}
      <div className={styles.actions}>
        <Button
          type="submit"
          size="md"
          className={styles.send}
          aria-disabled={send.isPending || undefined}
        >
          {send.isPending ? t("form.sending") : t("form.send")}
        </Button>
        <Button type="button" variant="secondary" size="md" onClick={onCancel}>
          {t("form.cancel")}
        </Button>
      </div>
      {ownerName ? (
        <p className={styles.note}>{t("form.note", { owner: ownerName })}</p>
      ) : null}
    </form>
  );
}
