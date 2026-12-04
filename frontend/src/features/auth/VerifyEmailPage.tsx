/**
 * `/verify-email?token=`: confirms the address from the mailed link once on arrival and shows
 * the result (confirmed, or an invalid or expired link). Confirming twice is harmless, so a
 * remount only repeats an idempotent call.
 */
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";
import { ACCOUNT_PATHS, panelHomePath } from "../../app/shell";
import { Alert, ButtonLink, LoadingState } from "../../design-system";
import { AccountEmailPage } from "./AccountEmailPage";
import styles from "./AccountEmailPage.module.css";
import { useVerifyEmail } from "./useAccountEmail";

/** The verification result page. */
export function VerifyEmailPage() {
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const { mutate, isPending, isSuccess, isError, isIdle } = useVerifyEmail();

  useEffect(() => {
    if (token !== "") mutate(token);
  }, [token, mutate]);

  const missingToken = token === "";
  return (
    <AccountEmailPage title={t("auth:verify.title")}>
      {isPending || (isIdle && !missingToken) ? <LoadingState label={t("auth:verify.checking")} /> : null}
      {isSuccess ? (
        <>
          <Alert tone="success" title={t("auth:verify.success")} />
          <ButtonLink to={panelHomePath("student")}>{t("auth:verify.continue")}</ButtonLink>
        </>
      ) : null}
      {isError || missingToken ? (
        <>
          <Alert tone="error" title={t("auth:verify.invalid")}>
            {t("auth:verify.invalidHelp")}
          </Alert>
          <p className={styles.text}>
            <Link to={ACCOUNT_PATHS.signIn}>{t("auth:verify.signIn")}</Link>
          </p>
        </>
      ) : null}
    </AccountEmailPage>
  );
}
