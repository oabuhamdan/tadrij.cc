/**
 * The frame of every public page (spec feature 3): skip link, navbar, the back bar when `back`
 * is given (every page except Home), `<main id="main">` and the footer, all drawn from the
 * viewer. A page sets its tab title with `usePageTitle`.
 */
import type { ReactNode } from "react";
import { SkipLink } from "../../design-system";
import { VerifyEmailNotice } from "../../features/auth/VerifyEmailNotice";
import { ConsentBanner } from "../../features/analytics/ConsentBanner";
import { usePageViews } from "../../features/analytics/useAnalytics";
import { BackBar, type BackLink } from "./BackBar";
import { SiteFooter } from "./SiteFooter";
import { SiteHeader } from "./SiteHeader";
import styles from "./SiteLayout.module.css";
import type { PublicSection } from "./sitePaths";
import { useViewer } from "./viewer";

interface SiteLayoutProps {
  /** The navbar section this page belongs to. */
  active?: PublicSection;
  /** Where "Back" goes; Home passes none. */
  back?: BackLink;
  /** The current page's name in the breadcrumb. */
  crumb?: string;
  children: ReactNode;
}

export function SiteLayout({ active, back, crumb, children }: SiteLayoutProps) {
  const viewerState = useViewer();
  usePageViews();
  return (
    <div className={styles.layout}>
      <SkipLink />
      <ConsentBanner />
      <header className={styles.header}>
        <SiteHeader viewerState={viewerState} active={active} />
        {back ? <BackBar back={back} crumb={crumb} /> : null}
      </header>
      <VerifyEmailNotice />
      <main id="main" tabIndex={-1} className={styles.main}>
        {children}
      </main>
      <SiteFooter viewerState={viewerState} />
    </div>
  );
}
