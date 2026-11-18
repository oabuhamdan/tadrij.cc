/** The toast API shared by `ToastProvider` and `useToast` (one toast at a time). */
import { createContext } from "react";

export interface ToastAction {
  /** The button text; "Undo" when left out. */
  label?: string;
  onAction: () => void;
}

export interface ToastOptions {
  /** Already-translated confirmation text. */
  message: string;
  /** An action that reverts what was just done (design: Undo). */
  action?: ToastAction;
  /** How long the toast stays; 5 s by default, 8 s when it has an action. */
  durationMs?: number;
}

export interface ToastApi {
  /** Shows a toast, replacing the one on screen. */
  show: (options: ToastOptions) => void;
  dismiss: () => void;
}

export const ToastContext = createContext<ToastApi | null>(null);

/** design note: a toast confirms for 5 s; with Undo it stays 8 s so there is time to revert. */
export const TOAST_DEFAULT_MS = 5000;
export const TOAST_WITH_ACTION_MS = 8000;

/**
 * Registers an element that toasts render into instead of the page's own region, and returns
 * the unregister function. An open modal dialog makes the rest of the page inert (even the top
 * layer), so a toast raised while it is open must live inside it to be usable.
 */
export type AttachToastOutlet = (element: HTMLElement) => () => void;

export const ToastOutletContext = createContext<AttachToastOutlet | null>(null);
