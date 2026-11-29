/** Debounced autosave: `schedule` after each change; the latest valid value is saved 800 ms after the last one, one request at a time. Pending changes are sent when the form unmounts. */
import { useEffect, useReducer, useState } from "react";
import {
  autosaveReducer,
  type AutosaveEvent,
  type AutosaveState,
} from "./autosave";

export const AUTOSAVE_DELAY_MS = 800;

/** The timer and the one-at-a-time rule, outside React so a hook only wires it up. */
class Autosaver<T> {
  private latest: { value: T } | null = null;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private saving = false;
  private again = false;
  private live = true;

  constructor(
    private readonly emit: (event: AutosaveEvent) => void,
    private save: (value: T) => Promise<void>,
  ) {}

  schedule(value: T, valid: boolean): void {
    this.clearTimer();
    this.emit({ type: "edit", valid });
    this.latest = valid ? { value } : null;
    if (!valid) return;
    this.timer = setTimeout(() => {
      this.timer = null;
      void this.run();
    }, AUTOSAVE_DELAY_MS);
  }

  /** The form is gone: send a change still waiting for its timer, and stop reporting state. */
  close(): void {
    this.live = false;
    if (this.timer === null) return;
    this.clearTimer();
    void this.run();
  }

  /** The latest `save` closure, so a timer started earlier uses current props. */
  setSave(save: (value: T) => Promise<void>): void {
    this.save = save;
  }

  open(): void {
    this.live = true;
  }

  private clearTimer(): void {
    if (this.timer !== null) clearTimeout(this.timer);
    this.timer = null;
  }

  private report(event: AutosaveEvent): void {
    if (this.live) this.emit(event);
  }

  private async run(): Promise<void> {
    if (this.saving) {
      this.again = true;
      return;
    }
    const pending = this.latest;
    if (pending === null) return;
    this.latest = null;
    this.saving = true;
    this.report({ type: "start" });
    try {
      await this.save(pending.value);
      this.report({ type: "success" });
    } catch {
      this.report({ type: "failure" });
    }
    this.saving = false;
    if (this.again) {
      this.again = false;
      void this.run();
    }
  }
}

export function useAutosave<T>(save: (value: T) => Promise<void>): {
  state: AutosaveState;
  schedule: (value: T, valid: boolean) => void;
} {
  const [state, dispatch] = useReducer(autosaveReducer, "idle");
  const [saver] = useState(() => new Autosaver<T>(dispatch, save));

  useEffect(() => {
    saver.setSave(save);
  });
  useEffect(() => {
    saver.open();
    return () => {
      saver.close();
    };
  }, [saver]);

  return {
    state,
    schedule: (value, valid) => {
      saver.schedule(value, valid);
    },
  };
}
