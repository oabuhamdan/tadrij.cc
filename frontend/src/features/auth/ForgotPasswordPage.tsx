/**
 * `/forgot-password`: an email form. Whatever the address, the answer is the same generic
 * confirmation, so the page never says whether an account exists (spec feature 2).
 */
import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { ApiError } from "../../api/ApiError";
import { ACCOUNT_PATHS } from "../../app/shell";
import { Alert, Button, Field } from "../../design-system";
import { AccountEmailPage } from "./AccountEmailPage";
import styles from "./AccountEmailPage.module.css";
import { fieldMessageKey } from "./signUpMessages";
import { emailReason, type FieldReason } from "./signUpRules";
import { useForgotPassword } from "./useAccountEmail";

/** The email form, then the generic confirmation. */
export function ForgotPasswordPage() {
  const { t } = useTranslation();
  const id = useId();
  const forgot = useForgotPassword();
  const [email, setEmail] = useState("");
  const [reason, setReason] = useState<FieldReason | undefined>();

  const onSubmit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (forgot.isPending) return;
    const found = emailReason(email);
    setReason(found);
    if (found) {
      document.getElementById(id)?.focus();
      return;
    }
    forgot.mutate(email.trim());
  };

  const failure = forgot.error instanceof ApiError ? forgot.error : null;
  const throttled = failure?.status === 429;
  const generic = forgot.isError && !throttled;

  return (
    <AccountEmailPage title={t("auth:forgotPage.title")}>
      {forgot.isSuccess ? (
        <>
          <Alert tone="success" title={t("auth:forgotPage.sent")}>
            {t("auth:forgotPage.sentHelp")}
          </Alert>
          <p className={styles.text}>
            <Link to={ACCOUNT_PATHS.signIn}>{t("auth:forgotPage.backToSignIn")}</Link>
          </p>
        </>
      ) : (
        <form className={styles.form} noValidate onSubmit={onSubmit}>
          <p className={styles.text}>{t("auth:forgotPage.intro")}</p>
          <Field
            id={id}
            label={t("auth:email.label")}
            type="email"
            autoComplete="email"
            dir="ltr"
            spellCheck={false}
            autoCapitalize="none"
            placeholder={t("auth:email.placeholder")}
            className={styles.email}
            required
            value={email}
            error={reason ? t(fieldMessageKey("email", reason)) : undefined}
            onChange={(event) => {
              setEmail(event.target.value);
              setReason(undefined);
            }}
          />
          {throttled ? <Alert tone="error" title={t("auth:errors.rateLimited")} /> : null}
          {generic ? <Alert tone="error" title={t("auth:errors.generic")} /> : null}
          <Button type="submit" className={styles.submit} disabled={forgot.isPending} aria-busy={forgot.isPending}>
            {forgot.isPending ? t("auth:forgotPage.busy") : t("auth:forgotPage.submit")}
          </Button>
          <p className={styles.text}>
            <Link to={ACCOUNT_PATHS.signIn}>{t("auth:forgotPage.backToSignIn")}</Link>
          </p>
        </form>
      )}
    </AccountEmailPage>
  );
}
