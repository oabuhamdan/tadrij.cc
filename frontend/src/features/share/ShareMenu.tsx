/**
 * The Share button and its menu (spec "Feature 2 share-previews"; design note P03/P10 header actions):
 * Copy link, WhatsApp, X, LinkedIn and, where the device has one, "Share...". Plain links only: no
 * third-party script. Keyboard like `AccountMenu`: arrows, Home and End move, Escape closes and
 * returns focus to the button. When the clipboard is blocked the address is offered in a read-only field.
 */
import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { trackEvent } from "../analytics/tag";
import { LINK_CHANNELS, shareLink, taggedAddress } from "./shareUrls";
import styles from "./ShareMenu.module.css";
import { useCopy } from "./useCopy";
import { usePageShareAddress } from "./usePageShareAddress";

interface ShareMenuProps {
  /** The canonical address to share, untagged. */
  address: string;
  /** The sentence that goes with it. */
  text: string;
  /** Names what is shared for screen readers ("Share Web Development"). */
  subject: string;
}

/** The index an arrow key moves focus to among `count` items, wrapping at both ends. */
function nextIndex(key: string, current: number, count: number): number | null {
  if (key === "ArrowDown") return (current + 1) % count;
  if (key === "ArrowUp") return (current - 1 + count) % count;
  if (key === "Home") return 0;
  if (key === "End") return count - 1;
  return null;
}

/** Viewport margin, in px, the popover keeps on both sides (design token `--gutter`). */
const VIEWPORT_MARGIN = 16;

/** The horizontal shift, in px, that brings a box spanning `left`..`right` inside the viewport margins. */
function clampShift(left: number, right: number, viewport: number): number {
  if (left < VIEWPORT_MARGIN) return VIEWPORT_MARGIN - left;
  if (right > viewport - VIEWPORT_MARGIN) return viewport - VIEWPORT_MARGIN - right;
  return 0;
}

export function ShareMenu({ address, text, subject }: ShareMenuProps) {
  const { t } = useTranslation("share");
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const fieldRef = useRef<HTMLInputElement>(null);
  const popoverRef = useRef<HTMLDivElement>(null);
  const menuId = useId();
  const fieldId = useId();
  const { state, copy, reset } = useCopy();
  const canShareNatively = typeof navigator.share === "function";

  const close = useCallback(() => {
    setOpen(false);
    reset();
  }, [reset]);

  // Keep the popover on screen wherever the button sits, in either direction.
  useLayoutEffect(() => {
    const popover = popoverRef.current;
    if (!open || popover === null) return;
    popover.style.translate = "0";
    const box = popover.getBoundingClientRect();
    popover.style.translate = `${clampShift(box.left, box.right, document.documentElement.clientWidth)}px`;
  }, [open]);

  useEffect(() => {
    if (open) menuRef.current?.querySelector<HTMLElement>("[role='menuitem']")?.focus();
  }, [open]);

  useEffect(() => {
    if (state !== "blocked") return;
    fieldRef.current?.focus();
    fieldRef.current?.select();
  }, [state]);

  useEffect(() => {
    if (!open) return;
    const onPointer = (event: PointerEvent) => {
      if (event.target instanceof Node && rootRef.current?.contains(event.target)) return;
      close();
    };
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [open, close]);

  const onKey = (event: KeyboardEvent<HTMLElement>) => {
    if (event.key === "Escape") {
      event.preventDefault();
      close();
      buttonRef.current?.focus();
      return;
    }
    if (event.key === "Tab") {
      close();
      return;
    }
    const items = [...(menuRef.current?.querySelectorAll<HTMLElement>("[role='menuitem']") ?? [])];
    const next = nextIndex(event.key, items.findIndex((item) => item === document.activeElement), items.length);
    if (next === null) return;
    event.preventDefault();
    items[next]?.focus();
  };

  const shareNatively = () => {
    close();
    trackEvent({ name: "share", channel: "native" });
    buttonRef.current?.focus();
    navigator.share({ title: text, text, url: taggedAddress(address, "native") }).catch(() => undefined);
  };

  const statusText = state === "copied" ? t("copied") : state === "blocked" ? t("blocked") : "";

  return (
    <div ref={rootRef} className={styles.root}>
      <button
        ref={buttonRef}
        type="button"
        className={styles.button}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        onClick={() => {
          if (open) close();
          else setOpen(true);
        }}
      >
        <ShareIcon />
        <span>{t("button")}</span>
        <span className="visually-hidden"> {subject}</span>
      </button>
      {open ? (
        <div ref={popoverRef} className={styles.popover}>
          <div ref={menuRef} id={menuId} role="menu" tabIndex={-1} aria-label={t("menuLabel", { subject })} className={styles.menu} onKeyDown={onKey}>
            {canShareNatively ? (
              <button type="button" role="menuitem" tabIndex={-1} className={styles.item} onClick={shareNatively}>
                {t("native")}
              </button>
            ) : null}
            <button
              type="button"
              role="menuitem"
              tabIndex={-1}
              className={styles.item}
              onClick={() => {
                trackEvent({ name: "share", channel: "copy" });
                void copy(taggedAddress(address, "copy"));
              }}
            >
              {t("copy")}
            </button>
            {LINK_CHANNELS.map((channel) => (
              <a
                key={channel}
                role="menuitem"
                tabIndex={-1}
                className={styles.item}
                href={shareLink({ address, text, channel })}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => {
                  trackEvent({ name: "share", channel });
                  close();
                }}
              >
                {t(`channel.${channel}`)}
                <span className="visually-hidden"> {t("newTab")}</span>
              </a>
            ))}
          </div>
          {state === "blocked" ? (
            <div className={styles.fallback}>
              <label htmlFor={fieldId} className={styles.fieldLabel}>
                {t("fieldLabel")}
              </label>
              <input
                ref={fieldRef}
                id={fieldId}
                readOnly
                dir="ltr"
                className={styles.field}
                value={taggedAddress(address, "copy")}
                onFocus={(event) => {
                  event.currentTarget.select();
                }}
                onKeyDown={onKey}
              />
            </div>
          ) : null}
          <p role="status" className={state === "idle" ? "visually-hidden" : styles.status}>
            {statusText}
          </p>
        </div>
      ) : null}
    </div>
  );
}

/** A Share button for the page being viewed, or nothing while the site info (the public origin) is unknown. */
export function PageShareMenu({ text, subject }: Pick<ShareMenuProps, "text" | "subject">) {
  const address = usePageShareAddress();
  if (address === null) return null;
  return <ShareMenu address={address} text={text} subject={subject} />;
}

function ShareIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="18" cy="5" r="3" />
      <circle cx="6" cy="12" r="3" />
      <circle cx="18" cy="19" r="3" />
      <path d="M8.6 10.5l6.8-4M8.6 13.5l6.8 4" />
    </svg>
  );
}
