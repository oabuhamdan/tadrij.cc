/** The "New token" form: a label, what the model may do and a lifetime; hands the issued secret to the page and keeps nothing itself. */
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Alert, Button, Field, Modal } from "../../design-system";
import styles from "./AiPathsPage.module.css";
import { ScopeChooser } from "./ScopeChooser";
import { SCOPES, type Scope } from "./scopes";
import { useIssueToken } from "./useAiTokens";

const LIFETIMES = [7, 30, 60, 90] as const;
const DEFAULT_LIFETIME = 30;
const MAX_LABEL = 60;

interface Props {
  open: boolean;
  onClose: () => void;
  /** Called once with the secret; the page shows it and drops it on close. */
  onIssued: (secret: string, scopes: Scope[]) => void;
}

/** The dialog; its form is mounted only while open, so it always starts empty. */
export function NewTokenModal({ open, onClose, onIssued }: Props) {
  const { t } = useTranslation("ai-paths");
  return (
    <Modal open={open} onClose={onClose} title={t("tokens.new.title")}>
      <NewTokenForm onClose={onClose} onIssued={onIssued} />
    </Modal>
  );
}

/** Message key for a failed issue; unknown failures get the generic one. */
function issueErrorKey(error: unknown): string {
  if (error instanceof ApiError && ["too_many_tokens", "ai_paths_disabled", "no_field"].includes(error.code)) return `tokens.errors.${error.code}`;
  return "tokens.errors.generic";
}

function NewTokenForm({ onClose, onIssued }: Omit<Props, "open">) {
  const { t } = useTranslation("ai-paths");
  const issue = useIssueToken();
  const [label, setLabel] = useState("");
  const [days, setDays] = useState(DEFAULT_LIFETIME);
  const [scopes, setScopes] = useState<Scope[]>([...SCOPES]);
  const [scopesError, setScopesError] = useState<string | undefined>();
  const [labelError, setLabelError] = useState<string | undefined>();
  const [failure, setFailure] = useState<string | undefined>();

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = label.trim();
    setFailure(undefined);
    if (!trimmed) return setLabelError(t("tokens.errors.labelRequired"));
    if (trimmed.length > MAX_LABEL) return setLabelError(t("tokens.errors.labelLong", { max: MAX_LABEL }));
    setLabelError(undefined);
    if (scopes.length === 0) return setScopesError(t("scopes.errors.required"));
    setScopesError(undefined);
    issue.mutate(
      { label: trimmed, expires_in_days: days, scopes },
      {
        onSuccess: (issued) => {
          onIssued(issued.secret, issued.token.scopes);
          issue.reset();
        },
        onError: (error) => {
          if (error instanceof ApiError && error.fields.scopes) setScopesError(t("scopes.errors.invalid"));
          else if (error instanceof ApiError && error.fields.label) setLabelError(t("tokens.errors.labelInvalid"));
          else setFailure(t(issueErrorKey(error)));
        },
      },
    );
  };

  return (
    <form className={styles.form} onSubmit={submit} noValidate>
      <Field label={t("tokens.new.label")} hint={t("tokens.new.labelHint", { max: MAX_LABEL })} value={label} error={labelError} required autoComplete="off" onChange={(event) => setLabel(event.target.value)} />
      <Field as="select" label={t("tokens.new.expiry")} value={days} onChange={(event) => setDays(Number(event.target.value))}>
        {LIFETIMES.map((value) => (
          <option key={value} value={value}>
            {t("tokens.new.days", { count: value })}
          </option>
        ))}
      </Field>
      <ScopeChooser value={scopes} error={scopesError} onChange={(value) => { setScopes(value); setScopesError(undefined); }} />
      {failure ? <Alert tone="error" title={failure} /> : null}
      <div className={styles.actions}>
        <Button variant="secondary" type="button" onClick={onClose}>
          {t("tokens.cancel")}
        </Button>
        <Button type="submit" disabled={issue.isPending}>
          {t("tokens.new.submit")}
        </Button>
      </div>
    </form>
  );
}
