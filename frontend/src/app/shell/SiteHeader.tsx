/**
 * The navbar (SiteHeader.dc.html; design note `n_comp`): logo, the six sections, the language
 * button and the account area. Visitor mode shows Sign in and Sign up; student mode (signed in)
 * shows My panel and the avatar menu. While the viewer is unknown the account area stays blank
 * at its width, so signed-in people never see sign-in links flash. Under 900px only the logo and
 * the "Menu" button remain (M01).
 */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { ButtonLink, GithubIcon } from "../../design-system";
import { useSiteSections } from "../../features/site-sections/useSiteSections";
import { AccountMenu } from "./AccountMenu";
import { LanguageButton } from "./LanguageButton";
import { Logo } from "./Logo";
import { PhoneMenu } from "./PhoneMenu";
import styles from "./SiteHeader.module.css";
import { ACCOUNT_PATHS, panelHomePath, GITHUB_URL, PUBLIC_PATHS, SPONSORS_PATH, type PublicSection } from "./sitePaths";
import type { ViewerState } from "./viewer";

/** Marks the Sponsors link; decorative, so hidden from screen readers. */
const HEART = "♥";

interface SiteHeaderProps {
  viewerState: ViewerState;
  /** The section this page belongs to: underlined and announced as the current page. */
  active?: PublicSection;
}

export function SiteHeader({ viewerState, active }: SiteHeaderProps) {
  const { t } = useTranslation();
  const { menu } = useSiteSections();
  return (
    <div className={styles.row}>
      <Logo />
      <nav aria-label={t("app:nav.main")} className={styles.nav}>
        {menu.map((section) => (
          <Link
            key={section}
            to={PUBLIC_PATHS[section]}
            className={section === active ? `${styles.navLink} ${styles.current}` : styles.navLink}
            aria-current={section === active ? "page" : undefined}
          >
            {t(`app:nav.${section}`)}
          </Link>
        ))}
      </nav>
      <Link to={SPONSORS_PATH} className={styles.sponsor}>
        <span aria-hidden="true">{HEART}</span> {t("app:nav.sponsors")}
      </Link>
      <div className={styles.wide}>
        <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer" className={styles.github} aria-label={t("app:footer.githubNewTab")}>
          <GithubIcon />
        </a>
        <LanguageButton look="header" />
        <AccountArea viewerState={viewerState} />
      </div>
      <div className={styles.phone}>
        <PhoneMenu viewerState={viewerState} />
      </div>
    </div>
  );
}

/** Blank while loading, Sign in and Sign up for a visitor, My panel and the avatar menu signed in. */
function AccountArea({ viewerState }: { viewerState: ViewerState }) {
  const { t } = useTranslation();
  if (viewerState.status === "loading") return <span className={styles.placeholder} />;
  if (viewerState.viewer === null) {
    return (
      <>
        <Link to={ACCOUNT_PATHS.signIn} className={styles.signIn}>
          {t("app:account.signIn")}
        </Link>
        <ButtonLink to={ACCOUNT_PATHS.signUp} size="md" className={styles.signUp}>
          {t("app:account.signUp")}
        </ButtonLink>
      </>
    );
  }
  return (
    <>
      <ButtonLink to={panelHomePath("student")} variant="secondary" size="md" className={styles.myPanel}>
        {t("app:account.myPanel")}
      </ButtonLink>
      <AccountMenu viewer={viewerState.viewer} />
    </>
  );
}
