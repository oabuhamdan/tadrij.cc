/** "Other ways": the team's public address (from `GET /api/site`) and the office hours. */
import { Trans, useTranslation } from "react-i18next";
import { Card } from "../../design-system";
import { useSiteInfo } from "../../app/shell";
import styles from "./Contact.module.css";

export function OtherWays() {
  const { t } = useTranslation();
  const site = useSiteInfo();
  return (
    <Card className={styles.sideCard}>
      <h2 className={styles.sideTitle}>{t("contact:other.title")}</h2>
      {site ? (
        <p className={styles.sideLine}>
          <Trans
            i18nKey="contact:other.email"
            values={{ email: site.contact_email }}
            components={{ mail: <a href={`mailto:${site.contact_email}`} dir="ltr" className={styles.address}>{site.contact_email}</a> }}
          />
        </p>
      ) : null}
      <p className={styles.sideHours}>{t("contact:other.hours")}</p>
    </Card>
  );
}
