/** Builds what a student adds once the topic's detail is known (design `n_unlock`): the fork panel's saved choice, and the topic page's locked note, level actions and checklist status. */
import { createElement } from "react";
import type { TFunction } from "i18next";
import type { useLanguage } from "../../i18n/useLanguage";
import type { MapNodeData, TopicDetailData } from "../roadmap-map/mapTypes";
import type { StudentExtras } from "../roadmap-map/studentExtras";
import { LevelActions } from "./LevelActions";
import type { ProgressData } from "./types";
import type { Unlocking } from "./useUnlocking";

type Lang = ReturnType<typeof useLanguage>["lang"];

interface StudentPanelInput {
  node: MapNodeData;
  progress: ProgressData;
  unlocking: Unlocking;
  t: TFunction;
  lang: Lang;
  /** Opens a branch head at its first level after the choice is saved. */
  onChosen: (slug: string) => void;
}

export function studentPanel(
  input: StudentPanelInput,
  detail: TopicDetailData,
): StudentExtras {
  const { node, progress, unlocking, t, lang } = input;
  const item = progress.nodes.find((n) => n.slug === node.slug);
  const state = item?.state ?? "locked";
  const completed: readonly string[] = item?.completed_depths ?? [];
  const before = detail.comes_after.map((n) => n.title[lang]).join(", ");

  if (detail.kind === "fork") {
    const chosen = progress.forks.find((f) => f.fork === node.slug)?.chosen ?? null;
    const locked = state === "locked";
    return {
      fork: {
        chosen,
        disabled: locked || unlocking.busy,
        note: locked
          ? t("my-roadmap:fork.note.locked", { topics: before })
          : t("my-roadmap:fork.note.open"),
        chosenLabel: t("my-roadmap:fork.chosen"),
        onChoose: (branch) => {
          void unlocking.choose(node.slug, branch).then((head) => {
            if (head) input.onChosen(head);
          });
        },
      },
    };
  }
  if (detail.kind !== "topic") return {};

  return {
    lockedNote:
      state === "locked" ? t("my-roadmap:locked.note", { topics: before }) : undefined,
    levelFooter:
      state === "locked"
        ? undefined
        : (context) =>
            createElement(LevelActions, {
              ...context,
              topic: node.slug,
              completedDepths: completed,
              unlocking,
            }),
    checklist: (level) => ({
      done: completed.includes(level.depth),
      doneLabel: t("my-roadmap:checklist.done"),
      notDoneLabel: t("my-roadmap:checklist.notDone"),
    }),
  };
}
