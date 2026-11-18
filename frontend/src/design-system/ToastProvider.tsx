/**
 * Toasts (`Main.dc.html` and `StatesAR.dc.html` status toast): one at a time, in a polite live
 * region that exists from the first render so screen readers announce each new toast. While a
 * modal dialog is open the toast renders into the dialog's `ToastOutlet` instead.
 */
import { useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { createPortal } from "react-dom";
import { useTranslation } from "react-i18next";
import { CheckIcon, CloseIcon } from "./icons";
import styles from "./Toast.module.css";
import {
  TOAST_DEFAULT_MS,
  TOAST_WITH_ACTION_MS,
  ToastContext,
  ToastOutletContext,
  type AttachToastOutlet,
  type ToastOptions,
} from "./toastContext";

interface ShownToast extends ToastOptions {
  id: number;
  durationMs: number;
}

/** Holds the current toast and renders the live region; mounted once in `App`. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<ShownToast | null>(null);
  const nextId = useRef(0);
  const dismiss = useCallback(() => {
    setToast(null);
  }, []);
  const show = useCallback((options: ToastOptions) => {
    nextId.current += 1;
    const durationMs = options.durationMs ?? (options.action ? TOAST_WITH_ACTION_MS : TOAST_DEFAULT_MS);
    setToast({ ...options, id: nextId.current, durationMs });
  }, []);
  const api = useMemo(() => ({ show, dismiss }), [show, dismiss]);
  const [outlets, setOutlets] = useState<HTMLElement[]>([]);
  const attach = useCallback<AttachToastOutlet>((element) => {
    setOutlets((list) => [...list, element]);
    return () => {
      setOutlets((list) => list.filter((other) => other !== element));
    };
  }, []);
  const outlet = outlets.at(-1);
  const shown = toast ? <Toast key={toast.id} toast={toast} onDismiss={dismiss} /> : null;
  return (
    <ToastContext.Provider value={api}>
      <ToastOutletContext.Provider value={attach}>{children}</ToastOutletContext.Provider>
      <div className={styles.region} role="status" aria-live="polite">
        {outlet ? null : shown}
      </div>
      {outlet && shown ? createPortal(shown, outlet) : null}
    </ToastContext.Provider>
  );
}

/** A toast region inside a modal dialog; the newest mounted outlet receives the toast. */
export function ToastOutlet() {
  const attach = useContext(ToastOutletContext);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!attach || !ref.current) return;
    return attach(ref.current);
  }, [attach]);
  return <div ref={ref} className={styles.region} role="status" aria-live="polite" />;
}

/** One toast: closes after its time, which pauses while it is hovered or focused. */
function Toast({ toast, onDismiss }: { toast: ShownToast; onDismiss: () => void }) {
  const { t } = useTranslation();
  const ref = useRef<HTMLDivElement>(null);
  const paused = usePausedWhileEngaged(ref, onDismiss);
  useCountdown(toast.durationMs, paused, onDismiss);
  const { action } = toast;
  return (
    <div ref={ref} className={styles.toast}>
      <span className={styles.check}>
        <CheckIcon size={16} />
      </span>
      <p className={styles.message}>{toast.message}</p>
      {action ? (
        <button
          type="button"
          className={styles.action}
          onClick={() => {
            action.onAction();
            onDismiss();
          }}
        >
          {action.label ?? t("design-system:undo")}
        </button>
      ) : null}
      <button type="button" className={styles.close} aria-label={t("design-system:dismiss")} onClick={onDismiss}>
        <CloseIcon size={16} />
      </button>
    </div>
  );
}

/** True while the pointer is over the toast or focus is inside it; Escape inside dismisses. */
function usePausedWhileEngaged(ref: RefObject<HTMLDivElement | null>, onDismiss: () => void): boolean {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const enter = () => {
      setHovered(true);
    };
    const leave = () => {
      setHovered(false);
    };
    const focusIn = () => {
      setFocused(true);
    };
    const focusOut = (event: FocusEvent) => {
      if (!element.contains(event.relatedTarget as Node | null)) setFocused(false);
    };
    const key = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      // Escape closes the toast only, not a dialog it sits in.
      event.preventDefault();
      event.stopPropagation();
      onDismiss();
    };
    element.addEventListener("mouseenter", enter);
    element.addEventListener("mouseleave", leave);
    element.addEventListener("focusin", focusIn);
    element.addEventListener("focusout", focusOut);
    element.addEventListener("keydown", key);
    return () => {
      element.removeEventListener("mouseenter", enter);
      element.removeEventListener("mouseleave", leave);
      element.removeEventListener("focusin", focusIn);
      element.removeEventListener("focusout", focusOut);
      element.removeEventListener("keydown", key);
    };
  }, [ref, onDismiss]);
  return hovered || focused;
}

/** Calls `onDone` after `durationMs` of not being paused (a timer, not the app clock). */
function useCountdown(durationMs: number, paused: boolean, onDone: () => void): void {
  const remaining = useRef(durationMs);
  useEffect(() => {
    if (paused) return;
    const started = performance.now();
    const timer = window.setTimeout(onDone, remaining.current);
    return () => {
      window.clearTimeout(timer);
      remaining.current = Math.max(0, remaining.current - (performance.now() - started));
    };
  }, [paused, onDone]);
}
