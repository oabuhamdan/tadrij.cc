/** `/sponsors`: a motivating invitation, what support pays for, and how to write to us. */
import { Trans, useTranslation } from "react-i18next";
import { ButtonLink, Card } from "../../design-system";
import { HOME_PATH, PUBLIC_PATHS, SiteLayout, usePageTitle, useSiteInfo } from "../../app/shell";
import { useSiteSections } from "../site-sections/useSiteSections";
import styles from "./Sponsors.module.css";

/** What a sponsorship pays for, in page order; the copy is under `reasons.<key>`. */
const REASONS = ["free", "trainers", "independent"] as const;

export function SponsorsPage() {
  const { t } = useTranslation("sponsors");
  const site = useSiteInfo();
  const { isVisible } = useSiteSections();
  const title = t("title");
  usePageTitle(title, { description: t("description") });

  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("back") }} crumb={title}>
      <div className={styles.page}>
        <header className={styles.hero}>
          <h1 className={styles.title}>{title}</h1>
          <p className={styles.motto}>{t("motto")}</p>
          <p className={styles.intro}>{t("intro")}</p>
        </header>
        <section aria-labelledby="sponsors-reasons" className={styles.section}>
          <h2 id="sponsors-reasons" className={styles.heading}>{t("reasons.title")}</h2>
          <ul className={styles.reasons}>
            {REASONS.map((key) => (
              <li key={key}>
                <Card className={styles.reason}>
                  <strong className={styles.reasonTitle}>{t(`reasons.${key}.title`)}</strong>
                  <span className={styles.reasonBody}>{t(`reasons.${key}.body`)}</span>
                </Card>
              </li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="sponsors-note" className={styles.section}>
          <h2 id="sponsors-note" className={styles.heading}>{t("note.title")}</h2>
          <Card className={styles.wall}>
            <p className={styles.wallBody}>{t("note.body")}</p>
          </Card>
        </section>
        <section aria-labelledby="sponsors-wall" className={styles.section}>
          <h2 id="sponsors-wall" className={styles.heading}>{t("wall.title")}</h2>
          <Card className={styles.wall}>
            <p className={styles.wallBody}>{t("wall.empty")}</p>
          </Card>
        </section>
        <section aria-labelledby="sponsors-join" className={styles.join}>
          <h2 id="sponsors-join" className={styles.heading}>{t("join.title")}</h2>
          <p className={styles.intro}>
            {site ? (
              <Trans
                t={t}
                i18nKey="join.body"
                values={{ email: site.contact_email }}
                components={{ mail: <a href={`mailto:${site.contact_email}`} dir="ltr" className={styles.address}>{site.contact_email}</a> }}
              />
            ) : (
              t("join.bodyLoading")
            )}
          </p>
          {isVisible("contact") ? (
            <ButtonLink to={PUBLIC_PATHS.contact} arrow>{t("join.action")}</ButtonLink>
          ) : null}
        </section>
      </div>
    </SiteLayout>
  );
}
