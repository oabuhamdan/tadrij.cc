/**
 * The avatar button and its menu (SiteHeader.dc.html; design note `s_panels`): lists only the
 * panels the viewer has. ArrowUp/ArrowDown (and Home/End) move, Escape closes and returns focus
 * to the button, a click outside or Tab away closes. "Sign out" is the last item, after a
 * separator (item 3 `auth`).
 */
import { useCallback, useEffect, useId, useRef, useState, type KeyboardEvent, type RefObject } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Avatar } from "../../design-system";
import styles from "./AccountMenu.module.css";
import { PANEL_LABEL_KEY } from "./panelLabels";
import { panelHomePath } from "./sitePaths";
import { useSignOut } from "./useSignOut";
import type { Viewer } from "./viewer";

interface AccountMenuProps {
  viewer: Viewer;
}

/** The index an arrow key moves focus to among `count` items, wrapping at both ends. */
function nextIndex(key: string, current: number, count: number): number | null {
  if (key === "ArrowDown") return (current + 1) % count;
  if (key === "ArrowUp") return (current - 1 + count) % count;
  if (key === "Home") return 0;
  if (key === "End") return count - 1;
  return null;
}

/** Closes the menu when a pointer goes down outside `ref`. */
function useCloseOnOutsidePointer(open: boolean, ref: RefObject<HTMLElement | null>, close: () => void): void {
  useEffect(() => {
    if (!open) return;
    const onPointer = (event: PointerEvent) => {
      if (event.target instanceof Node && ref.current?.contains(event.target)) return;
      close();
    };
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [open, ref, close]);
}

/** The signed-in viewer's account button and "Your panels" menu. */
export function AccountMenu({ viewer }: AccountMenuProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const menuId = useId();
  const { signOut } = useSignOut();
  const headingId = useId();
  const close = useCallback(() => {
    setOpen(false);
  }, []);
  useCloseOnOutsidePointer(open, rootRef, close);

  useEffect(() => {
    if (open) menuRef.current?.querySelector<HTMLElement>("[role='menuitem']")?.focus();
  }, [open]);

  const onMenuKey = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
      buttonRef.current?.focus();
      return;
    }
    if (event.key === "Tab") {
      setOpen(false);
      return;
    }
    const items = [...(menuRef.current?.querySelectorAll<HTMLElement>("[role='menuitem']") ?? [])];
    const current = items.findIndex((item) => item === document.activeElement);
    const next = nextIndex(event.key, current, items.length);
    if (next === null) return;
    event.preventDefault();
    items[next]?.focus();
  };

  return (
    <div ref={rootRef} className={styles.root}>
      <button
        ref={buttonRef}
        type="button"
        className={styles.button}
        aria-label={t("app:account.menu")}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        onClick={() => {
          setOpen((was) => !was);
        }}
      >
        <Avatar name={viewer.display_name} size={38} decorative />
      </button>
      {open ? (
        <div className={styles.popover}>
          <span id={headingId} className={styles.heading}>
            {t("app:account.yourPanels")}
          </span>
          <div ref={menuRef} id={menuId} role="menu" tabIndex={-1} aria-labelledby={headingId} className={styles.menu} onKeyDown={onMenuKey}>
            {viewer.panels.map((panel) => (
              <Link key={panel} role="menuitem" tabIndex={-1} to={panelHomePath(panel)} className={styles.item} onClick={close}>
                {t(PANEL_LABEL_KEY[panel])}
              </Link>
            ))}
            <span role="separator" className={styles.separator} />
            <button
              type="button"
              role="menuitem"
              tabIndex={-1}
              className={`${styles.item} ${styles.signOut}`}
              onClick={() => {
                close();
                buttonRef.current?.focus();
                signOut();
              }}
            >
              {t("app:account.signOut")}
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
