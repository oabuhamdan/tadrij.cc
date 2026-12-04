/**
 * The frame of every panel screen (spec feature 4): skip link, the navbar in panel mode, the back
 * bar when `back` is given, the side menu beside the content (stacked above it under 1024px) and
 * the footer. A guard picks what the viewer may see: a skeleton while unknown, a sign-in prompt
 * for a visitor (or when the API could not say), a no-access message for a viewer without this
 * panel. The guard is presentation only; every panel endpoint authorizes on the server.
 */
import type { ReactNode } from "react";
import { SkipLink } from "../../design-system";
import { VerifyEmailNotice } from "../../features/auth/VerifyEmailNotice";
import { BackBar, type BackLink } from "./BackBar";
import { PanelGuardState } from "./PanelGuardState";
import { PanelHeader } from "./PanelHeader";
import type { PanelBadges, PanelItemKey } from "./panelItems";
import styles from "./PanelLayout.module.css";
import { PanelSide } from "./PanelSide";
import { SiteFooter } from "./SiteFooter";
import { canEnterPanel, useViewer } from "./viewer";
import type { Panel } from "./viewer";

interface PanelLayoutProps<P extends Panel> {
  panel: P;
  /** The side-menu item this screen is. */
  active: PanelItemKey<P>;
  /** Panel screens usually go back to the site. */
  back?: BackLink;
  crumb?: string;
  /** "New" counts per item from the screen's own data; zero or missing draws nothing. */
  badges?: PanelBadges<P>;
  children: ReactNode;
}

export function PanelLayout<P extends Panel>({ panel, active, back, crumb, badges, children }: PanelLayoutProps<P>) {
  const viewerState = useViewer();
  const viewer = viewerState.viewer;
  if (viewerState.status === "loading" || viewer === null || !canEnterPanel(viewer, panel)) {
    return <PanelGuardState viewerState={viewerState} />;
  }
  return (
    <div className={styles.layout}>
      <SkipLink />
      <header className={styles.header}>
        <PanelHeader place={{ panel, active }} viewer={viewer} />
        {back ? <BackBar back={back} crumb={crumb} /> : null}
      </header>
      <VerifyEmailNotice />
      <div className={styles.body}>
        <PanelSide panel={panel} viewer={viewer} active={active} badges={badges} />
        <main id="main" tabIndex={-1} className={styles.main}>
          {children}
        </main>
      </div>
      <SiteFooter viewerState={viewerState} />
    </div>
  );
}
