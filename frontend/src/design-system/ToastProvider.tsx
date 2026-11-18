/**
 * Toasts (`Main.dc.html` and `StatesAR.dc.html` status toast): one at a time, in a polite live
 * region that exists from the first render so screen readers announce each new toast.
 */
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react";
import { useTranslation } from "react-i18next";
import { CheckIcon, CloseIcon } from "./icons";
import styles from "./Toast.module.css";
import { TOAST_DEFAULT_MS, TOAST_WITH_ACTION_MS, ToastContext, type ToastOptions } from "./toastContext";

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
  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className={styles.region} role="status" aria-live="polite">
        {toast ? <Toast key={toast.id} toast={toast} onDismiss={dismiss} /> : null}
      </div>
    </ToastContext.Provider>
  );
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
      if (event.key === "Escape") onDismiss();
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
