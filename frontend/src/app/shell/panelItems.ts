/**
 * Each panel's side-menu items (PanelSide.dc.html; design note `n_comp`: different items for
 * student, path owner and admin), in menu order, with their address and label key. The order and
 * the addresses come from `PANEL_PATHS`, so the side menu and the phone menu always agree.
 */
import { PANEL_PATHS } from "./sitePaths";
import type { Panel } from "./viewer";

/** The item keys of one panel ("overview", "roadmap", … for the student panel). */
export type PanelItemKey<P extends Panel> = keyof (typeof PANEL_PATHS)[P] & string;

/** How many new things wait behind each item; only counts above zero draw a badge. */
export type PanelBadges<P extends Panel> = Partial<Record<PanelItemKey<P>, number>>;

export interface PanelItem<P extends Panel> {
  key: PanelItemKey<P>;
  to: string;
  labelKey: string;
}

/** The panel's items in side-menu order. */
export function panelItems<P extends Panel>(panel: P): PanelItem<P>[] {
  const paths: Record<string, string> = PANEL_PATHS[panel];
  return Object.entries(paths).map(([key, to]) => ({
    key: key as PanelItemKey<P>, // the keys of PANEL_PATHS[panel], read back as its own type
    to,
    labelKey: `app:panel.items.${panel}.${key}`,
  }));
}

/** Which panel a screen is in and which of its items it is (the header and phone menu mark it). */
export interface PanelPlace {
  panel: Panel;
  active: string;
}
