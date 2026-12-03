/** What a student adds to a topic: the fork panel's saved choice, and the topic page's locked note, level actions and checklist status (my-roadmap); a visitor passes none. */
import type { ReactNode } from "react";
import type { Depth } from "../../design-system";
import type { LevelData } from "./mapTypes";

export interface LevelFooterContext {
  level: LevelData;
  /** How many levels the owner has written for this topic. */
  available: number;
  onLevel: (depth: Depth) => void;
}

export interface ForkExtras {
  /** The branch head the student chose, or null before a choice. */
  chosen: string | null;
  /** True until the fork's predecessors are finished. */
  disabled: boolean;
  note: string;
  chosenLabel: string;
  onChoose: (slug: string) => void;
}

export interface ChecklistExtras {
  done: boolean;
  doneLabel: string;
  notDoneLabel: string;
}

export interface StudentExtras {
  /** Replaces the visitor's locked note. */
  lockedNote?: string;
  fork?: ForkExtras;
  /** Actions under the open level (complete, undo, go deeper). */
  levelFooter?: (context: LevelFooterContext) => ReactNode;
  /** Done or not done for the rows of the open level. */
  checklist?: (level: LevelData) => ChecklistExtras;
}
