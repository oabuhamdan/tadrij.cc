/** How a link kind looks in the editor: its monogram and colour class (the visitor map draws the same). */
import type { LinkKind } from "./linkRules";
import kindStyles from "./linkKinds.module.css";

export const MONOGRAM: Record<LinkKind, string> = {
  discord: "D",
  telegram: "T",
  whatsapp: "W",
  github: "G",
  youtube: "Y",
  link: "#",
};

export const kindClass = (kind: LinkKind): string => kindStyles[kind] ?? "";
