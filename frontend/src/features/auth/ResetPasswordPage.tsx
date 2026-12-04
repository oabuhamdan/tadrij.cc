/**
 * `/reset-password?token=`: a new password with the sign-up rules and messages. Success says
 * the password changed and links to sign in (the server ends every session, no auto sign-in);
 * an invalid or expired token points back to "forgot password".
 */
import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { ApiError } from "../../api/ApiError";
import { ACCOUNT_PATHS } from "../../app/shell";
import { Alert, Button, ButtonLink, Field } from "../../design-system";
import { AccountEmailPage } from "./AccountEmailPage";
import styles from "./AccountEmailPage.module.css";
import { FORGOT_PASSWORD_PATH } from "./accountPaths";
import { fieldMessageKey, serverFieldErrors } from "./signUpMessages";
import { passwordReason, type FieldReason } from "./signUpRules";
import { useResetPassword } from "./useAccountEmail";

/** The new-password form, then the success or invalid-link state. */
export function ResetPasswordPage() {
  const { t } = useTranslation();
  const id = useId();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const reset = useResetPassword();
  const [password, setPassword] = useState("");
  const [reason, setReason] = useState<FieldReason | undefined>();

  const showReason = (found: FieldReason | undefined): void => {
    setReason(found);
    if (found) document.getElementById(id)?.focus();
  };

  const onSubmit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (reset.isPending) return;
    const found = passwordReason(password);
    showReason(found);
    if (found) return;
    reset.mutate(
      { token, password },
      {
        onError: (error) => {
          showReason(serverFieldErrors(error).password);
        },
      },
    );
  };

  const failure = reset.error instanceof ApiError ? reset.error : null;
  const invalidLink = token === "" || (failure?.status === 400 && failure.code === "invalid_token");
  const throttled = failure?.status === 429;
  const generic = reset.isError && !invalidLink && !throttled && serverFieldErrors(reset.error).password === undefined;

  return (
    <AccountEmailPage title={t("auth:resetPage.title")}>
      {reset.isSuccess ? (
        <>
          <Alert tone="success" title={t("auth:resetPage.success")} />
          <ButtonLink to={ACCOUNT_PATHS.signIn}>{t("auth:resetPage.signIn")}</ButtonLink>
        </>
      ) : null}
      {!reset.isSuccess && invalidLink ? (
        <>
          <Alert tone="error" title={t("auth:resetPage.invalid")}>
            {t("auth:resetPage.invalidHelp")}
          </Alert>
          <p className={styles.text}>
            <Link to={FORGOT_PASSWORD_PATH}>{t("auth:resetPage.askAgain")}</Link>
          </p>
        </>
      ) : null}
      {!reset.isSuccess && !invalidLink ? (
        <form className={styles.form} noValidate onSubmit={onSubmit}>
          <Field
            id={id}
            label={t("auth:resetPage.newPassword")}
            type="password"
            autoComplete="new-password"
            hint={t("auth:password.hint")}
            required
            value={password}
            error={reason ? t(fieldMessageKey("password", reason)) : undefined}
            onChange={(event) => {
              setPassword(event.target.value);
              setReason(undefined);
            }}
          />
          {throttled ? <Alert tone="error" title={t("auth:errors.rateLimited")} /> : null}
          {generic ? <Alert tone="error" title={t("auth:errors.generic")} /> : null}
          <Button type="submit" className={styles.submit} disabled={reset.isPending} aria-busy={reset.isPending}>
            {reset.isPending ? t("auth:resetPage.busy") : t("auth:resetPage.submit")}
          </Button>
        </form>
      ) : null}
    </AccountEmailPage>
  );
}
