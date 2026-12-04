/**
 * The phone menu's panel part (spec feature 4, "Phone menu in panel mode"): who is in which
 * panel, the current panel's items with the current one marked, then the viewer's other panels.
 * The public sections follow it in `PhoneMenu`.
 */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Avatar, ChevronForward } from "../../design-system";
import { useSiteSections } from "../../features/site-sections/useSiteSections";
import { panelItems, type PanelPlace } from "./panelItems";
import { PANEL_LABEL_KEY } from "./panelLabels";
import styles from "./PhoneMenu.module.css";
import { panelHomePath } from "./sitePaths";
import type { Viewer } from "./viewer";

interface PhonePanelBlockProps {
  place: PanelPlace;
  viewer: Viewer;
  onNavigate: () => void;
}

export function PhonePanelBlock({ place, viewer, onNavigate }: PhonePanelBlockProps) {
  const { t } = useTranslation();
  const { isVisible } = useSiteSections();
  const title = t(PANEL_LABEL_KEY[place.panel]);
  const others = viewer.panels.filter((panel) => panel !== place.panel);
  return (
    <>
      <div className={styles.who}>
        <Avatar name={viewer.display_name} size={48} decorative />
        <span className={styles.whoText}>
          <strong className={styles.name}>{viewer.display_name}</strong>
          <span className={styles.count}>{title}</span>
        </span>
      </div>
      <nav aria-label={title} className={styles.nav}>
        {panelItems(place.panel, isVisible).map((item) => {
          const current = item.key === place.active;
          return (
            <Link
              key={item.key}
              to={item.to}
              aria-current={current ? "page" : undefined}
              className={current ? `${styles.navLink} ${styles.currentLink}` : styles.navLink}
              onClick={onNavigate}
            >
              <span>{t(item.labelKey)}</span>
              <ChevronForward className={styles.chevron} />
            </Link>
          );
        })}
      </nav>
      {others.length > 0 ? (
        <section className={styles.card} aria-label={t("app:panel.otherPanels")}>
          <span className={styles.count}>{t("app:panel.otherPanels")}</span>
          {others.map((panel) => (
            <Link key={panel} to={panelHomePath(panel)} className={styles.panelLink} onClick={onNavigate}>
              {t(PANEL_LABEL_KEY[panel])}
            </Link>
          ))}
        </section>
      ) : null}
    </>
  );
}
