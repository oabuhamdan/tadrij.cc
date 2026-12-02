/** The brand logo link to Home (SiteHeader.dc.html: ink tile, dotted trail, amber bars). */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useBrand } from "../../features/seo/useBrand";
import styles from "./Logo.module.css";
import { HOME_PATH } from "./sitePaths";

interface LogoProps {
  /** Called when the link is chosen (the phone menu closes itself). */
  onNavigate?: () => void;
}

/** One link named "{{brand}} home"; the drawing is decorative, the API's brand name is shown. */
export function Logo({ onNavigate }: LogoProps) {
  const { t } = useTranslation();
  const brand = useBrand();
  return (
    <Link to={HOME_PATH} className={styles.logo} aria-label={t("app:nav.home")} onClick={onNavigate}>
      <svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true" focusable="false">
        <rect className={styles.tile} width="36" height="36" rx="11" />
        <path
          className={styles.trail}
          d="M8 27c6 0 5-9 10-9s5-8 10-8"
          strokeWidth="2.4"
          fill="none"
          strokeLinecap="round"
          strokeDasharray="0.1 5"
        />
        <rect className={styles.bar} x="22" y="7" width="10" height="3" rx="1.5" />
        <rect className={`${styles.bar} ${styles.barFaint}`} x="22" y="12" width="10" height="3" rx="1.5" />
        <circle className={styles.start} cx="8" cy="27" r="3" />
      </svg>
      <strong className={styles.word}>{brand.name}</strong>
    </Link>
  );
}
