/**
 * The navbar in panel mode (SiteHeader.dc.html, mode "panel"; design note `n_comp`): logo, the
 * panel name chip, "View site", the language button and the avatar menu. The six public sections
 * are not shown here; on a phone they are in the menu, after the panel's own items.
 */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { AccountMenu } from "./AccountMenu";
import { LanguageButton } from "./LanguageButton";
import { Logo } from "./Logo";
import { PANEL_LABEL_KEY } from "./panelLabels";
import type { PanelPlace } from "./panelItems";
import styles from "./PanelHeader.module.css";
import { PhoneMenu } from "./PhoneMenu";
import { HOME_PATH } from "./sitePaths";
import type { Viewer } from "./viewer";

interface PanelHeaderProps {
  place: PanelPlace;
  /** The signed-in viewer who has this panel (the panel guard already checked). */
  viewer: Viewer;
}

export function PanelHeader({ place, viewer }: PanelHeaderProps) {
  const { t } = useTranslation();
  return (
    <div className={styles.row}>
      <Logo />
      <span className={styles.chip}>{t(PANEL_LABEL_KEY[place.panel])}</span>
      <div className={styles.wide}>
        <Link to={HOME_PATH} className={styles.viewSite}>
          {t("app:panel.viewSite")}
        </Link>
        <LanguageButton look="header" />
        <AccountMenu viewer={viewer} />
      </div>
      <div className={styles.phone}>
        <PhoneMenu viewerState={{ status: "ready", viewer }} place={place} />
      </div>
    </div>
  );
}
