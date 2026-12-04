/**
 * The visitor's analytics choice (ADR 0013): `granted`, `denied` or none yet. It is a first-party
 * preference kept in `localStorage` under `tadrij.analytics-consent` (not an identifier); when
 * storage is blocked the choice lives for the page's lifetime only. The banner shows while there
 * is no choice, or while the footer's "Cookie settings" has reopened it.
 */

export type Consent = "granted" | "denied";

export const CONSENT_KEY = "tadrij.analytics-consent";

export interface ConsentState {
  /** The stored choice, or null when the visitor has not chosen. */
  choice: Consent | null;
  /** True while the footer link has asked for the banner again. */
  reopened: boolean;
}

interface ConsentStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export interface ConsentStore {
  get(): ConsentState;
  subscribe(listener: () => void): () => void;
  choose(choice: Consent): void;
  reopen(): void;
}

/** The browser's storage, or null where it is missing or throws (private window, blocked data). */
function browserStorage(): ConsentStorage | null {
  try {
    return typeof localStorage === "undefined" ? null : localStorage;
  } catch {
    return null;
  }
}

function readChoice(storage: ConsentStorage | null): Consent | null {
  try {
    const value = storage?.getItem(CONSENT_KEY);
    return value === "granted" || value === "denied" ? value : null;
  } catch {
    return null;
  }
}

/** A consent store over `storage`; the app uses one instance on the browser's storage. */
export function createConsentStore(storage: ConsentStorage | null): ConsentStore {
  let state: ConsentState = { choice: readChoice(storage), reopened: false };
  const listeners = new Set<() => void>();
  const update = (next: ConsentState) => {
    state = next;
    listeners.forEach((listener) => {
      listener();
    });
  };
  return {
    get: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    choose(choice) {
      try {
        storage?.setItem(CONSENT_KEY, choice);
      } catch {
        // Storage refused the write: the choice still holds for this page.
      }
      update({ choice, reopened: false });
    },
    reopen() {
      update({ ...state, reopened: true });
    },
  };
}

export const consent = createConsentStore(browserStorage());
