/** The closing call to action (P01) and the "become a trainer" link to Contact Us (roadmap item 18 hand-off). */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS } from "../../app/shell";
import styles from "./ClosingCta.module.css";
import { MainActionButton } from "./MainActionButton";
import { useMainAction } from "./useMainAction";

const BECOME_TRAINER = `${PUBLIC_PATHS.contact}?subject=become_trainer`;

export function ClosingCta() {
  const { t } = useTranslation("landing");
  const { signedIn } = useMainAction();
  return (
    <section className={styles.section} aria-labelledby="closing-title">
      <div className={styles.band}>
        <div className={styles.text}>
          <h2 id="closing-title" className={styles.title}>
            {t("closing.title")}
          </h2>
          {signedIn ? null : <p className={styles.body}>{t("closing.body")}</p>}
        </div>
        <MainActionButton variant="accent" />
      </div>
      <p className={styles.trainer}>
        {t("closing.teach")} <Link to={BECOME_TRAINER}>{t("closing.becomeTrainer")}</Link>
      </p>
    </section>
  );
}
