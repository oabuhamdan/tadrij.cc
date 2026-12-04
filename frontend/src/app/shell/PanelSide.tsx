/**
 * The panel side menu (PanelSide.dc.html): who is in which panel (initial square in the panel's
 * colours, name, panel title), the panel's five items on a dashed trail with the current one
 * marked, optional "new" badges, and "Your other panels" (design note `s_panels`: only panels the
 * viewer has). It follows the page direction.
 */
import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router";
import { initialOf } from "../../design-system";
import { useSiteSections } from "../../features/site-sections/useSiteSections";
import { PANEL_LABEL_KEY } from "./panelLabels";
import { panelItems, type PanelBadges, type PanelItemKey } from "./panelItems";
import styles from "./PanelSide.module.css";
import { panelHomePath } from "./sitePaths";
import { isAdminOutsideOwnerPanel, type Panel, type Viewer } from "./viewer";

interface PanelSideProps<P extends Panel> {
  panel: P;
  viewer: Viewer;
  /** The item this screen is: white, bold and announced as the current page. */
  active: PanelItemKey<P>;
  badges?: PanelBadges<P>;
}

export function PanelSide<P extends Panel>({ panel, viewer, active, badges }: PanelSideProps<P>) {
  const { t } = useTranslation();
  const { isVisible } = useSiteSections();
  const panelKey: Panel = panel;
  const title = t(PANEL_LABEL_KEY[panelKey]);
  const others = viewer.panels.filter((other) => other !== panel);
  const carriedPath = useCarriedPath(panel, viewer);
  return (
    <aside aria-label={title} className={styles.side}>
      <Trail />
      <div className={styles.identity}>
        <span aria-hidden="true" className={`${styles.initial} ${styles[panel]}`}>
          {initialOf(viewer.display_name)}
        </span>
        <span className={styles.who}>
          <strong className={styles.name}>{viewer.display_name}</strong>
          <span className={styles.title}>{title}</span>
        </span>
      </div>
      <nav aria-label={title} className={styles.nav}>
        <span aria-hidden="true" className={styles.dashes} />
        {panelItems(panel, isVisible).map((item) => {
          const current = item.key === active;
          return (
            <Link
              key={item.key}
              to={carriedPath ? `${item.to}?path=${encodeURIComponent(carriedPath)}` : item.to}
              aria-current={current ? "page" : undefined}
              className={current ? `${styles.item} ${styles.current}` : styles.item}
            >
              <span aria-hidden="true" className={styles.dot} />
              <span className={styles.label}>{t(item.labelKey)}</span>
              <Badge count={badges?.[item.key] ?? 0} />
            </Link>
          );
        })}
      </nav>
      {others.length > 0 ? (
        <div className={styles.others}>
          <span className={styles.othersTitle}>{t("app:panel.otherPanels")}</span>
          {others.map((other) => (
            <Link key={other} to={panelHomePath(other)} className={styles.otherLink}>
              {t(PANEL_LABEL_KEY[other])}
            </Link>
          ))}
        </div>
      ) : null}
    </aside>
  );
}

/** The `?path=` an admin in the owner panel carries from page to page, so the menu stays on the same path. */
function useCarriedPath(panel: Panel, viewer: Viewer): string | null {
  const { search } = useLocation();
  if (panel !== "owner" || !isAdminOutsideOwnerPanel(viewer)) return null;
  return new URLSearchParams(search).get("path");
}

/** An amber count pill, read as "3 new" rather than a bare number; nothing for zero. */
function Badge({ count }: { count: number }) {
  const { t } = useTranslation();
  if (count <= 0) return null;
  return (
    <span className={styles.badge}>
      <span aria-hidden="true">{count}</span>
      <span className="visually-hidden">{t("app:panel.badge", { count })}</span>
    </span>
  );
}

/** The faint trail lines behind the menu (decorative). */
function Trail() {
  return (
    <svg aria-hidden="true" className={styles.trail} viewBox="0 0 280 600" preserveAspectRatio="xMidYMid slice">
      <g fill="none" stroke="currentColor" strokeWidth="1.3">
        <path d="M-10 520 C 80 470 160 540 290 480" />
        <path d="M-10 550 C 90 500 170 570 290 510" />
        <path d="M-10 580 C 100 530 180 600 290 540" />
      </g>
    </svg>
  );
}
