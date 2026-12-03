/** The sign-up line a visitor sees under a topic's levels. */
import { useTranslation } from "react-i18next";
import { ButtonLink } from "../../design-system";
import { useSignUpHref } from "../roadmap-map/useSignUpHref";
import styles from "./TopicPage.module.css";

export function VisitorPrompt() {
  const { t } = useTranslation();
  const signUpHref = useSignUpHref();
  return (
    <div className={styles.prompt}>
      <p>{t("roadmap-map:panel.visitor.text")}</p>
      <ButtonLink to={signUpHref}>
        {t("roadmap-map:panel.visitor.cta")}
      </ButtonLink>
    </div>
  );
}
