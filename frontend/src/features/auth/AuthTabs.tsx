/**
 * The two tabs of P12 in design order (Create account, Sign in). Each tab is its own address,
 * so choosing one navigates (replacing the entry, keeping `?next`). Arrow keys follow the
 * reading direction (in Arabic ArrowLeft moves to the next tab), Home and End jump; focus is
 * roving and lands on the chosen tab after the page changes.
 */
import { useEffect, useRef, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate } from "react-router";
import { ACCOUNT_PATHS } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./AuthPage.module.css";
import { withNext } from "./safeNext";

export type AuthTab = "signUp" | "signIn";

/** Design order of the tabs. */
const TABS: readonly AuthTab[] = ["signUp", "signIn"];

export const AUTH_PANEL_ID = "auth-panel";

/** The DOM id of a tab, which the panel names in `aria-labelledby`. */
export function authTabId(tab: AuthTab): string {
  return `auth-tab-${tab}`;
}

/** Set on the navigation a key press makes, so the new page focuses its selected tab. */
interface TabNavigationState {
  focusTab?: boolean;
}

/** The tab a key moves to from `current`, or null for any other key. */
function tabForKey(key: string, current: AuthTab, dir: "ltr" | "rtl"): AuthTab | null {
  const index = TABS.indexOf(current);
  const forward = dir === "rtl" ? "ArrowLeft" : "ArrowRight";
  const backward = dir === "rtl" ? "ArrowRight" : "ArrowLeft";
  if (key === forward) return TABS[(index + 1) % TABS.length] ?? null;
  if (key === backward) return TABS[(index - 1 + TABS.length) % TABS.length] ?? null;
  if (key === "Home") return TABS[0] ?? null;
  if (key === "End") return TABS[TABS.length - 1] ?? null;
  return null;
}

interface AuthTabsProps {
  selected: AuthTab;
  /** The raw `?next` of this page, carried to the other tab when safe. */
  next: string | null;
  /** The raw query of the carried route (`path`, `depth`), kept when switching tabs. */
  carried?: string;
}

/** The tablist; choosing a tab navigates to its address. */
export function AuthTabs({ selected, next, carried = "" }: AuthTabsProps) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();
  const selectedRef = useRef<HTMLButtonElement>(null);
  const focusTab = (location.state as TabNavigationState | null)?.focusTab === true;

  useEffect(() => {
    if (focusTab) selectedRef.current?.focus();
  }, [focusTab, selected]);

  const choose = (tab: AuthTab, byKey: boolean): void => {
    if (tab === selected) return;
    const state: TabNavigationState = { focusTab: byKey };
    const base = withNext(ACCOUNT_PATHS[tab], next);
    const to = carried ? `${base}${base.includes("?") ? "&" : "?"}${carried}` : base;
    void navigate(to, { replace: true, state });
  };

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>): void => {
    const tab = tabForKey(event.key, selected, dir);
    if (tab === null) return;
    event.preventDefault();
    choose(tab, true);
  };

  return (
    <div role="tablist" aria-label={t("auth:tabs.label")} className={styles.tabs}>
      {TABS.map((tab) => {
        const isSelected = tab === selected;
        return (
          <button
            key={tab}
            ref={isSelected ? selectedRef : undefined}
            type="button"
            role="tab"
            id={authTabId(tab)}
            aria-selected={isSelected}
            aria-controls={AUTH_PANEL_ID}
            tabIndex={isSelected ? 0 : -1}
            className={isSelected ? `${styles.tab} ${styles.tabSelected}` : styles.tab}
            onKeyDown={onKeyDown}
            onClick={() => {
              choose(tab, false);
            }}
          >
            {t(`auth:tab.${tab}`)}
          </button>
        );
      })}
    </div>
  );
}
