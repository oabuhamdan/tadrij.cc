/**
 * The footer (SiteFooter.dc.html): brand and tagline, two labelled link groups, the contact
 * email from `GET /api/site` (omitted while loading or on error), the language button and the
 * copyright year from the app clock. It follows the page direction.
 */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useToday } from "../../clock";
import { CookieSettingsButton } from "../../features/analytics/CookieSettingsButton";
import { useSiteSections } from "../../features/site-sections/useSiteSections";
import { useBrand } from "../../features/seo/useBrand";
import { LanguageButton } from "./LanguageButton";
import styles from "./SiteFooter.module.css";
import { ACCOUNT_PATHS, LEGAL_PATHS, panelHomePath, GITHUB_URL, PUBLIC_PATHS, SPONSORS_PATH } from "./sitePaths";
import { useSiteInfo } from "./useSiteInfo";
import type { ViewerState } from "./viewer";

interface SiteFooterProps {
  viewerState: ViewerState;
}

/** Sign in for a visitor, My panel when signed in, nothing while the viewer is unknown. */
function AccountLink({ viewerState }: SiteFooterProps) {
  const { t } = useTranslation();
  if (viewerState.status === "loading") return null;
  if (viewerState.viewer === null) {
    return (
      <Link to={ACCOUNT_PATHS.signIn} className={styles.link}>
        {t("app:account.signIn")}
      </Link>
    );
  }
  return (
    <Link to={panelHomePath("student")} className={styles.link}>
      {t("app:account.myPanel")}
    </Link>
  );
}

export function SiteFooter({ viewerState }: SiteFooterProps) {
  const { t } = useTranslation();
  const site = useSiteInfo();
  const { isVisible } = useSiteSections();
  const brand = useBrand();
  const year = useToday().slice(0, 4);
  return (
    <footer className={styles.footer}>
      <FooterTrail />
      <div className={styles.inner}>
        <div className={styles.brandBlock}>
          <strong className={styles.brand}>{brand.name}</strong>
          <p className={styles.tagline}>{t("app:footer.tagline")}</p>
        </div>
        <nav aria-label={t("app:footer.learn")} className={styles.group}>
          <strong className={styles.heading}>{t("app:footer.learn")}</strong>
          <Link to={PUBLIC_PATHS.roadmaps} className={styles.link}>{t("app:nav.roadmaps")}</Link>
          {isVisible("courses") ? <Link to={PUBLIC_PATHS.courses} className={styles.link}>{t("app:nav.courses")}</Link> : null}
          {isVisible("live") ? <Link to={PUBLIC_PATHS.live} className={styles.link}>{t("app:nav.live")}</Link> : null}
          {isVisible("calendar") ? <Link to={PUBLIC_PATHS.calendar} className={styles.link}>{t("app:nav.calendar")}</Link> : null}
        </nav>
        <nav aria-label={t("app:footer.about")} className={styles.group}>
          <strong className={styles.heading}>{t("app:footer.about")}</strong>
          {isVisible("trainers") ? <Link to={PUBLIC_PATHS.trainers} className={styles.link}>{t("app:nav.trainers")}</Link> : null}
          {isVisible("contact") ? <Link to={PUBLIC_PATHS.contact} className={styles.link}>{t("app:nav.contact")}</Link> : null}
          <Link to={SPONSORS_PATH} className={styles.link}>{t("app:footer.sponsors")}</Link>
          {isVisible("missing-arabic") ? <Link to={PUBLIC_PATHS["missing-arabic"]} className={styles.link}>{t("app:footer.missingArabic")}</Link> : null}
          <Link to={LEGAL_PATHS.privacy} className={styles.link}>{t("app:footer.privacy")}</Link>
          <Link to={LEGAL_PATHS.terms} className={styles.link}>{t("app:footer.terms")}</Link>
          <AccountLink viewerState={viewerState} />
        </nav>
        <div className={styles.contact}>
          <strong className={styles.heading}>{t("app:footer.writeToUs")}</strong>
          {site ? (
            <a href={`mailto:${site.contact_email}`} className={styles.email}>
              {site.contact_email}
            </a>
          ) : null}
          <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer" className={styles.email} aria-label={t("app:footer.githubNewTab")}>
            {t("app:footer.github")}
          </a>
          <LanguageButton look="footer" />
          <CookieSettingsButton />
          <span className={styles.copyright}>{t("app:footer.copyright", { year })}</span>
        </div>
      </div>
    </footer>
  );
}

/** The faint contour lines and the amber dotted trail behind the footer (decorative). */
function FooterTrail() {
  return (
    <svg className={styles.trail} aria-hidden="true" focusable="false" viewBox="0 0 1440 280" preserveAspectRatio="xMidYMid slice">
      <g className={styles.contours} fill="none" strokeWidth="1.4">
        <path d="M-20 240 C 200 180 380 260 620 200 S 1000 120 1460 170" />
        <path d="M-20 270 C 220 210 400 290 640 230 S 1020 150 1460 200" />
        <path d="M-20 60 C 240 20 460 100 700 50 S 1100 10 1460 40" />
      </g>
      <path
        className={styles.amberTrail}
        d="M1380 40 C 1200 60 1180 160 1000 170 S 760 120 620 210"
        fill="none"
        strokeWidth="3"
        strokeDasharray="1 10"
        strokeLinecap="round"
      />
    </svg>
  );
}
