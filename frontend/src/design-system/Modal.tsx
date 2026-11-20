/**
 * A modal dialog on the native `<dialog>` with `showModal()`, so the rest of the page is inert.
 * It is labelled by its title, keeps Tab inside, closes on Escape, locks page scroll and gives
 * focus back to whatever opened it. A toast raised while it is open renders inside it (the rest
 * of the page is inert). The phone menu (M01) is a full-screen `Modal`.
 */
import { useEffect, useId, useRef, type ReactNode, type RefObject } from "react";
import { useTranslation } from "react-i18next";
import { ChevronBack, CloseIcon } from "./icons";
import styles from "./Modal.module.css";
import { ToastOutlet } from "./ToastProvider";

interface ModalProps {
  open: boolean;
  /** Called on Escape and the close button; the parent sets `open` to false. */
  onClose: () => void;
  title: string;
  /** "md" a centred dialog; "full" covers the screen (phone menu); "sheet" a bottom sheet from 72 px below the top (M03). */
  size?: "md" | "full" | "sheet";
  /** Replaces the default close button label ("Close"). */
  closeLabel?: string;
  /** The dialog's id, for an opener's `aria-controls`. */
  id?: string;
  children: ReactNode;
}

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

function focusables(root: HTMLElement): HTMLElement[] {
  return [...root.querySelectorAll<HTMLElement>(FOCUSABLE)];
}

/** Keeps Tab on the dialog's own controls, wrapping at both ends. */
function trapTab(event: KeyboardEvent, dialog: HTMLDialogElement): void {
  if (event.key !== "Tab") return;
  const items = focusables(dialog);
  const first = items[0];
  const last = items[items.length - 1];
  if (!first || !last) return;
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

/** A controlled modal: render it with `open` and close it from `onClose`. */
export function Modal({ open, onClose, title, size = "md", closeLabel, id, children }: ModalProps) {
  const { t } = useTranslation();
  const ref = useRef<HTMLDialogElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const titleId = useId();
  useOpenEffect(open, ref, titleRef);

  return (
    <dialog
      ref={ref}
      id={id}
      className={`${styles.dialog} ${styles[size]}`}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      {open ? (
        <>
          {size === "sheet" ? <span className={styles.handle} aria-hidden="true" /> : null}
          <header className={styles.header}>
            <h2 id={titleId} ref={titleRef} tabIndex={-1} className={styles.title}>
              {title}
            </h2>
            <button type="button" className={styles.close} onClick={onClose}>
              {size === "sheet" ? <ChevronBack size={18} /> : <CloseIcon size={18} />}
              <span>{closeLabel ?? t("design-system:close")}</span>
            </button>
          </header>
          <div className={styles.body}>{children}</div>
          <ToastOutlet />
        </>
      ) : null}
    </dialog>
  );
}

/** Opens the dialog, focuses its first control, traps Tab, locks scroll; undoes it all on close. */
function useOpenEffect(
  open: boolean,
  ref: RefObject<HTMLDialogElement | null>,
  titleRef: RefObject<HTMLHeadingElement | null>,
): void {
  useEffect(() => {
    const dialog = ref.current;
    if (!open || !dialog) return;
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const root = document.documentElement;
    const previousOverflow = root.style.overflow;
    if (!dialog.open) dialog.showModal();
    root.style.overflow = "hidden";
    const first = focusables(dialog)[0];
    (first ?? titleRef.current)?.focus();
    const trap = (event: KeyboardEvent) => {
      trapTab(event, dialog);
    };
    dialog.addEventListener("keydown", trap);
    return () => {
      dialog.removeEventListener("keydown", trap);
      if (dialog.open) dialog.close();
      root.style.overflow = previousOverflow;
      if (opener?.isConnected) opener.focus();
    };
  }, [open, ref, titleRef]);
}
