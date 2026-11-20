/** Where Home's main button goes: sign-up for a visitor (and while the viewer loads), the panel once signed in. */
import { ACCOUNT_PATHS, panelHomePath, useViewer } from "../../app/shell";

export interface MainAction {
  to: string;
  /** Key in the `landing` namespace. */
  labelKey: "hero.start" | "hero.openPanel";
  signedIn: boolean;
}

export function useMainAction(): MainAction {
  const { viewer } = useViewer();
  if (!viewer) return { to: ACCOUNT_PATHS.signUp, labelKey: "hero.start", signedIn: false };
  const panel = viewer.panels.includes("student") ? "student" : (viewer.panels[0] ?? "student");
  return { to: panelHomePath(panel), labelKey: "hero.openPanel", signedIn: true };
}
