/** The state of an autosaved form as a pure reducer, so the debounce flow is testable without timers. */
export type AutosaveState =
  "idle" | "pending" | "saving" | "saved" | "failed" | "blocked";

export type AutosaveEvent =
  | { type: "edit"; valid: boolean }
  | { type: "start" }
  | { type: "success" }
  | { type: "failure" };

/**
 * An edit waits ("pending") or, when invalid, is "blocked" (nothing is sent). A result that
 * arrives after a newer edit does not hide that edit: the state stays pending or blocked.
 */
export function autosaveReducer(
  state: AutosaveState,
  event: AutosaveEvent,
): AutosaveState {
  switch (event.type) {
    case "edit":
      return event.valid ? "pending" : "blocked";
    case "start":
      return "saving";
    case "success":
      return state === "saving" ? "saved" : state;
    case "failure":
      return state === "saving" ? "failed" : state;
  }
}
