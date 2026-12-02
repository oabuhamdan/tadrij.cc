import { describe, expect, it, vi } from "vitest";
import { CONSENT_KEY, createConsentStore } from "./consent";

function memoryStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial));
  return { getItem: (key: string) => data.get(key) ?? null, setItem: (key: string, value: string) => void data.set(key, value) };
}

describe("consent store", () => {
  it("starts without a choice, remembers one and reads it back", () => {
    const storage = memoryStorage();
    const store = createConsentStore(storage);
    expect(store.get().choice).toBeNull();
    store.choose("denied");
    expect(storage.getItem(CONSENT_KEY)).toBe("denied");
    expect(createConsentStore(storage).get().choice).toBe("denied");
  });

  it("ignores a stored value it does not know", () => {
    expect(createConsentStore(memoryStorage({ [CONSENT_KEY]: "maybe" })).get().choice).toBeNull();
  });

  it("reopens the banner and closes it on the next choice", () => {
    const store = createConsentStore(memoryStorage({ [CONSENT_KEY]: "granted" }));
    const listener = vi.fn();
    store.subscribe(listener);
    store.reopen();
    expect(store.get()).toEqual({ choice: "granted", reopened: true });
    store.choose("denied");
    expect(store.get()).toEqual({ choice: "denied", reopened: false });
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it("keeps the choice for the page when storage throws", () => {
    const store = createConsentStore({
      getItem: () => {
        throw new Error("blocked");
      },
      setItem: () => {
        throw new Error("blocked");
      },
    });
    store.choose("granted");
    expect(store.get().choice).toBe("granted");
  });
});
