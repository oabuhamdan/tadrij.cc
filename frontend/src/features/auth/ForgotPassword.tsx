/** "Forgot your password?" (P12): a link under the password to the `/forgot-password` page (ADR 0016). */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import styles from "./AuthPage.module.css";
import { FORGOT_PASSWORD_PATH } from "./accountPaths";

/** The link to the page that mails a reset link. */
export function ForgotPassword() {
  const { t } = useTranslation();
  return (
    <div className={styles.forgot}>
      <Link className={styles.forgotLink} to={FORGOT_PASSWORD_PATH}>
        {t("auth:forgot.link")}
      </Link>
    </div>
  );
}
