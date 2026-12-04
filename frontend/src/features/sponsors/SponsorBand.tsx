/** The Home page's call to back the platform: an amber card that opens `/sponsors`. */
import { useTranslation } from "react-i18next";
import { ButtonLink } from "../../design-system";
import { SPONSORS_PATH } from "../../app/shell";
import styles from "./SponsorBand.module.css";

export function SponsorBand() {
  const { t } = useTranslation("sponsors");
  return (
    <section aria-labelledby="sponsor-band-title" className={styles.band}>
      <div className={styles.text}>
        <h2 id="sponsor-band-title" className={styles.title}>{t("band.title")}</h2>
        <p className={styles.body}>{t("motto")}</p>
      </div>
      <ButtonLink to={SPONSORS_PATH} variant="accent" arrow>{t("band.action")}</ButtonLink>
    </section>
  );
}
