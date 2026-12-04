/**
 * The "Create account" tab (P12): name, email and password, checked in the browser with the
 * server's rules, then sent. Field problems show under their field and focus moves to the first
 * one; a taken email offers "Sign in instead"; throttling and other failures show an alert.
 * "Continue with Google" shows above the fields when the site offers it (ADR 0016).
 */
import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { ACCOUNT_PATHS } from "../../app/shell";
import { Alert, Button, ButtonLink, Field } from "../../design-system";
import styles from "./AuthPage.module.css";
import { GoogleButton } from "./GoogleButton";
import { withNext } from "./safeNext";
import { fieldMessageKey, serverFieldErrors } from "./signUpMessages";
import { validateSignUp, type SignUpErrors, type SignUpField, type SignUpValues } from "./signUpRules";
import { useSignUp } from "./useSignUp";

/** Fields in the order they are shown, which is the order focus looks for the first problem. */
const FIELD_ORDER: readonly SignUpField[] = ["name", "email", "password"];

const EMPTY: SignUpValues = { name: "", email: "", password: "" };

type FailureAlert = "exists" | "rateLimited" | "generic";

/** Which alert a failed request shows; a 422 with field reasons shows them on the fields instead. */
function failureAlert(error: unknown): FailureAlert | null {
  if (!(error instanceof ApiError)) return "generic";
  if (error.status === 409 && error.code === "account_exists") return "exists";
  if (error.status === 429) return "rateLimited";
  if (Object.keys(serverFieldErrors(error)).length > 0) return null;
  return "generic";
}

interface SignUpFormProps {
  /** The raw `?next`, carried to "Sign in instead" when safe. */
  next: string | null;
  /** Called once the account exists, just before the viewer switches to the new person. */
  onSignedUp: () => void;
}

/** The sign-up form: validates, sends, and shows field errors or the failure alert. */
export function SignUpForm({ next, onSignedUp }: SignUpFormProps) {
  const { t } = useTranslation();
  const idPrefix = useId();
  const signUp = useSignUp(onSignedUp);
  const [values, setValues] = useState<SignUpValues>(EMPTY);
  const [errors, setErrors] = useState<SignUpErrors>({});
  const ids: Record<SignUpField, string> = {
    name: `${idPrefix}-name`,
    email: `${idPrefix}-email`,
    password: `${idPrefix}-password`,
  };

  const showErrors = (found: SignUpErrors): void => {
    setErrors(found);
    const first = FIELD_ORDER.find((field) => found[field] !== undefined);
    if (first) document.getElementById(ids[first])?.focus();
  };

  const onSubmit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (signUp.isPending) return;
    const found = validateSignUp(values);
    showErrors(found);
    if (Object.keys(found).length > 0) return;
    signUp.mutate(values, {
      onError: (error) => {
        showErrors(serverFieldErrors(error));
      },
    });
  };

  const change = (field: SignUpField) => (value: string) => {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: undefined }));
  };

  const errorText = (field: SignUpField): string | undefined => {
    const reason = errors[field];
    return reason ? t(fieldMessageKey(field, reason)) : undefined;
  };

  const alert = signUp.isError ? failureAlert(signUp.error) : null;

  return (
    <form className={styles.form} noValidate onSubmit={onSubmit}>
      <h1 className={styles.heading}>{t("auth:signUp.heading")}</h1>
      <GoogleButton next={next} />
      <Field
        id={ids.name}
        label={t("auth:name.label")}
        type="text"
        autoComplete="name"
        required
        value={values.name}
        error={errorText("name")}
        onChange={(event) => {
          change("name")(event.target.value);
        }}
      />
      <Field
        id={ids.email}
        label={t("auth:email.label")}
        type="email"
        autoComplete="email"
        dir="ltr"
        spellCheck={false}
        autoCapitalize="none"
        placeholder={t("auth:email.placeholder")}
        className={styles.email}
        required
        value={values.email}
        error={errorText("email")}
        onChange={(event) => {
          change("email")(event.target.value);
        }}
      />
      <Field
        id={ids.password}
        label={t("auth:password.label")}
        type="password"
        autoComplete="new-password"
        hint={t("auth:password.hint")}
        required
        value={values.password}
        error={errorText("password")}
        onChange={(event) => {
          change("password")(event.target.value);
        }}
      />
      {alert === "exists" ? (
        <Alert
          tone="error"
          title={t("auth:signUp.exists")}
          action={
            <ButtonLink variant="secondary" size="md" to={withNext(ACCOUNT_PATHS.signIn, next)}>
              {t("auth:signUp.signInInstead")}
            </ButtonLink>
          }
        />
      ) : null}
      {alert === "rateLimited" ? <Alert tone="error" title={t("auth:errors.rateLimited")} /> : null}
      {alert === "generic" ? <Alert tone="error" title={t("auth:errors.generic")} /> : null}
      <Button type="submit" className={styles.submit} disabled={signUp.isPending} aria-busy={signUp.isPending}>
        {signUp.isPending ? t("auth:signUp.busy") : t("auth:signUp.submit")}
      </Button>
      <p className={styles.hint}>{t("auth:signUp.hint")}</p>
    </form>
  );
}
