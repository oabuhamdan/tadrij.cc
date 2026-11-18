/**
 * The navbar's second row (SiteHeader.dc.html; design note `n_comp`: on every screen except
 * Home): a back button and a breadcrumb ending in the current page.
 */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { ChevronBack } from "../../design-system";
import styles from "./BackBar.module.css";

/** Where "Back" goes and what the breadcrumb calls that place. */
export interface BackLink {
  to: string;
  label: string;
}

interface BackBarProps {
  back: BackLink;
  /** The current page's name, the breadcrumb's last step. */
  crumb?: string;
}

export function BackBar({ back, crumb }: BackBarProps) {
  const { t } = useTranslation();
  return (
    <div className={styles.bar}>
      <div className={styles.inner}>
        <Link to={back.to} className={styles.back}>
          <ChevronBack />
          {t("app:back.back")}
        </Link>
        <nav aria-label={t("app:back.crumbs")} className={styles.crumbs}>
          <Link to={back.to} className={styles.crumbLink}>
            {back.label}
          </Link>
          {crumb ? (
            <>
              <span aria-hidden="true">/</span>
              <span aria-current="page" className={styles.current}>
                {crumb}
              </span>
            </>
          ) : null}
        </nav>
      </div>
    </div>
  );
}
