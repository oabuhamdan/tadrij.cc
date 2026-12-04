/**
 * The "Sign in" tab (P12): email and password. The browser only checks that both are filled
 * (the server does not reveal its rules here); a wrong email or password gets one generic alert,
 * the password is cleared and focus goes back to the email. Where to go afterwards is the page's
 * signed-in redirect. "Continue with Google" shows above the fields when the site offers it.
 */
import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { Alert, Button, Field } from "../../design-system";
import styles from "./AuthPage.module.css";
import { GoogleButton } from "./GoogleButton";
import { ForgotPassword } from "./ForgotPassword";
import { fieldMessageKey, serverFieldErrors } from "./signUpMessages";
import type { SignUpErrors } from "./signUpRules";
import { useSignIn, type SignInValues } from "./useSignIn";

type SignInField = keyof SignInValues;
type SignInErrors = Pick<SignUpErrors, SignInField>;

const FIELD_ORDER: readonly SignInField[] = ["email", "password"];

const EMPTY: SignInValues = { email: "", password: "" };

type FailureAlert = "invalid" | "rateLimited" | "generic";

/** Empty fields only: the server trims the email, never the password. */
function validateSignIn(values: SignInValues): SignInErrors {
  const errors: SignInErrors = {};
  if (values.email.trim() === "") errors.email = "missing";
  if (values.password === "") errors.password = "missing";
  return errors;
}

/** Which alert a failed request shows; a 422 with field reasons shows them on the fields instead. */
function failureAlert(error: unknown): FailureAlert | null {
  if (!(error instanceof ApiError)) return "generic";
  if (error.status === 401) return "invalid";
  if (error.status === 429) return "rateLimited";
  if (Object.keys(serverFieldErrors(error)).length > 0) return null;
  return "generic";
}

/** The sign-in form: checks for empty fields, sends, and shows field errors or the failure alert. */
interface SignInFormProps {
  /** The raw `?next`, carried through Google sign-in when safe. */
  next: string | null;
}

export function SignInForm({ next }: SignInFormProps) {
  const { t } = useTranslation();
  const idPrefix = useId();
  const signIn = useSignIn();
  const [values, setValues] = useState<SignInValues>(EMPTY);
  const [errors, setErrors] = useState<SignInErrors>({});
  const ids: Record<SignInField, string> = { email: `${idPrefix}-email`, password: `${idPrefix}-password` };

  const showErrors = (found: SignInErrors): void => {
    setErrors(found);
    const first = FIELD_ORDER.find((field) => found[field] !== undefined);
    if (first) document.getElementById(ids[first])?.focus();
  };

  const onSubmit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (signIn.isPending) return;
    const found = validateSignIn(values);
    showErrors(found);
    if (Object.keys(found).length > 0) return;
    signIn.mutate(values, {
      onError: (error) => {
        if (error instanceof ApiError && error.status === 401) {
          setValues((current) => ({ ...current, password: "" }));
          document.getElementById(ids.email)?.focus();
          return;
        }
        showErrors(serverFieldErrors(error));
      },
    });
  };

  const change = (field: SignInField) => (value: string) => {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: undefined }));
  };

  const errorText = (field: SignInField): string | undefined => {
    const reason = errors[field];
    return reason ? t(fieldMessageKey(field, reason)) : undefined;
  };

  const alert = signIn.isError ? failureAlert(signIn.error) : null;

  return (
    <form className={styles.form} noValidate onSubmit={onSubmit}>
      <h1 className={styles.heading}>{t("auth:signIn.heading")}</h1>
      <GoogleButton next={next} />
      <Field
        id={ids.email}
        label={t("auth:email.label")}
        type="email"
        autoComplete="username"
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
        autoComplete="current-password"
        required
        value={values.password}
        error={errorText("password")}
        onChange={(event) => {
          change("password")(event.target.value);
        }}
      />
      <ForgotPassword />
      {alert === "invalid" ? <Alert tone="error" title={t("auth:signIn.invalid")} /> : null}
      {alert === "rateLimited" ? <Alert tone="error" title={t("auth:errors.rateLimited")} /> : null}
      {alert === "generic" ? <Alert tone="error" title={t("auth:errors.generic")} /> : null}
      <Button type="submit" className={styles.submit} disabled={signIn.isPending} aria-busy={signIn.isPending}>
        {signIn.isPending ? t("auth:signIn.busy") : t("auth:signIn.submit")}
      </Button>
      <p className={styles.hint}>{t("auth:signIn.hint")}</p>
    </form>
  );
}
