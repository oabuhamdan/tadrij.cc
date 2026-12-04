/** The brand logo link to Home: the Tadrij symbol (assets/brand) and the brand name. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import symbolUrl from "../../assets/brand/tadrij-symbol.svg";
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
      <img src={symbolUrl} alt="" width="47" height="36" className={styles.symbol} />
      <strong className={styles.word}>{brand.name}</strong>
    </Link>
  );
}
