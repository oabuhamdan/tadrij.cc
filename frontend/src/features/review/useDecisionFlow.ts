/**
 * The owner's answer to the open suggestion: the note being typed, the required-note check
 * (design O06: changes and decline need a reason), the write, the next row opening, the toast
 * with Undo and the "Already handled" case (409 `not_waiting`, `not_undoable`).
 */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useToast } from "../../design-system";
import { ApiError } from "../../api/ApiError";
import { focusNote, NOTE_REQUIRED, type ReviewDecision, type ReviewItem } from "./reviewTypes";
import { useDecide, useUndo } from "./useReviewWrites";

/** design O06: the toast offers Undo for 6 seconds. */
export const UNDO_TOAST_MS = 6000;

interface FlowOptions {
  slug: string;
  current: ReviewItem | null;
  waiting: readonly ReviewItem[];
  /** Opens a row (writes `?open=`). */
  onOpen: (id: number) => void;
}

/** What `useDecisionFlow` hands to the decision panel and the page's keys. */
export type DecisionFlow = ReturnType<typeof useDecisionFlow>;

export function useDecisionFlow({ slug, current, waiting, onOpen }: FlowOptions) {
  const { t } = useTranslation("review");
  const toast = useToast();
  const decide = useDecide(slug);
  const undoWrite = useUndo(slug);
  const [note, setNote] = useState("");
  const [noteMissing, setNoteMissing] = useState(false);
  const [handled, setHandled] = useState(false);
  const [lastId, setLastId] = useState<number | null>(null);
  const [noteFor, setNoteFor] = useState<number | null>(current?.id ?? null);
  const pending = decide.isPending || undoWrite.isPending;

  // A note belongs to the row it was typed for: another row opens with an empty field.
  if ((current?.id ?? null) !== noteFor) {
    setNoteFor(current?.id ?? null);
    setNote("");
    setNoteMissing(false);
  }

  useEffect(() => {
    if (lastId === null) return;
    const timer = window.setTimeout(() => {
      setLastId(null);
    }, UNDO_TOAST_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [lastId]);

  function changeNote(value: string): void {
    setNote(value);
    setNoteMissing(false);
  }

  function failed(error: unknown): void {
    if (error instanceof ApiError && error.status === 409) setHandled(true);
  }

  function undoDecision(id: number): void {
    setLastId(null);
    toast.dismiss();
    undoWrite.mutate(id, {
      onSuccess: () => {
        setHandled(false);
        onOpen(id);
      },
      onError: failed,
    });
  }

  /** The Z key: undoes the last decision while its toast is still offering Undo. */
  function undo(): void {
    if (lastId !== null && !pending) undoDecision(lastId);
  }

  function answer(decision: ReviewDecision): void {
    if (!current || pending) return;
    const text = note.trim();
    if (text === "" && NOTE_REQUIRED.includes(decision)) {
      setNoteMissing(true);
      focusNote();
      return;
    }
    const index = waiting.findIndex((item) => item.id === current.id);
    const next = waiting[index + 1] ?? waiting[index - 1] ?? null;
    decide.mutate(
      {
        id: current.id,
        decision,
        note: decision === "snooze" || text === "" ? null : text,
      },
      {
        onSuccess: () => {
          setHandled(false);
          setLastId(current.id);
          if (next) onOpen(next.id);
          toast.show({
            message: t(`toast.${decision}`, { author: current.author.name }),
            action: {
              onAction: () => {
                undoDecision(current.id);
              },
            },
            durationMs: UNDO_TOAST_MS,
          });
        },
        onError: failed,
      },
    );
  }

  /** A key of `shortcutFor`; `2` with nothing written yet only asks for the reason (answer's note check). */
  function press(shortcut: ReviewDecision | "undo"): void {
    if (shortcut === "undo") undo();
    else if (current) answer(shortcut);
  }

  return {
    note,
    changeNote,
    noteMissing,
    pending,
    handled,
    answer,
    undo,
    press,
  };
}
