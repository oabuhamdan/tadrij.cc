/** The visitor's invitation to sign up to save progress and target; the page leaves it out for a signed-in viewer. */
import { useTranslation } from "react-i18next";
import { ButtonLink } from "../../design-system";
import styles from "./SignUpBanner.module.css";
import { useSignUpHref } from "./useSignUpHref";

export function SignUpBanner() {
  const { t } = useTranslation();
  const signUpHref = useSignUpHref();
  return (
    <div className={styles.banner}>
      <p className={styles.text}>{t("roadmap-map:signUp.text")}</p>
      <ButtonLink to={signUpHref}>{t("roadmap-map:signUp.cta")}</ButtonLink>
    </div>
  );
}
