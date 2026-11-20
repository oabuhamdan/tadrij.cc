/** The visitor's invitation to sign up to save progress and target; the page leaves it out for a signed-in viewer. */
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router";
import { ACCOUNT_PATHS } from "../../app/shell";
import { ButtonLink } from "../../design-system";
import { withNext } from "../auth/safeNext";
import styles from "./SignUpBanner.module.css";

export function SignUpBanner() {
  const { t } = useTranslation();
  const location = useLocation();
  return (
    <div className={styles.banner}>
      <p className={styles.text}>{t("roadmap-map:signUp.text")}</p>
      <ButtonLink
        to={withNext(
          ACCOUNT_PATHS.signUp,
          `${location.pathname}${location.search}`,
        )}
      >
        {t("roadmap-map:signUp.cta")}
      </ButtonLink>
    </div>
  );
}
