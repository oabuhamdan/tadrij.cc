/**
 * The student's panel actions (`PUT/DELETE .../levels/{depth}`, `PUT .../forks/{fork}/choice`).
 * Each answer replaces the cached progress. Completing shows the celebration toast with Undo
 * (design `n_unlock`); a refused undo shows the server's message and leaves the map. One request
 * at a time: a second click while one is in flight is ignored.
 */
import { useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, ok } from "../../api/client";
import { ApiError } from "../../api/ApiError";
import { useToast, type Depth } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import type { MapNodeData } from "../roadmap-map/mapTypes";
import { newlyAvailable } from "./studentMaps";
import type { ProgressData } from "./types";
import { progressKey } from "./useProgress";

export interface Unlocking {
  /** True while a request is in flight (buttons are disabled). */
  busy: boolean;
  complete: (topic: string, depth: Depth) => Promise<void>;
  undo: (topic: string, depth: Depth) => Promise<void>;
  /** Saves the branch; resolves with the chosen head's slug when the server accepted it. */
  choose: (fork: string, branch: string) => Promise<string | null>;
}

export function useUnlocking(
  pathSlug: string,
  nodes: readonly MapNodeData[],
): Unlocking {
  const queryClient = useQueryClient();
  const toast = useToast();
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(false);
  const key = progressKey(pathSlug);
  const params = (topic: string, depth: Depth) => ({
    params: { path: { slug: pathSlug, topic, depth } },
  });

  /** Runs one request, keeps the answer, and turns a refusal into a toast; null on failure. */
  async function run(
    request: () => Promise<ProgressData>,
  ): Promise<ProgressData | null> {
    if (inFlight.current) return null;
    inFlight.current = true;
    setBusy(true);
    try {
      const progress = await request();
      queryClient.setQueryData(key, progress);
      return progress;
    } catch (error) {
      const message =
        error instanceof ApiError ? error.message : t("my-roadmap:undo.failed");
      toast.show({ message });
      return null;
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  const undo = async (topic: string, depth: Depth) => {
    await run(() =>
      ok(
        api.DELETE(
          "/api/me/paths/{slug}/topics/{topic}/levels/{depth}",
          params(topic, depth),
        ),
      ),
    );
  };

  const complete = async (topic: string, depth: Depth) => {
    const before = queryClient.getQueryData<ProgressData>(key);
    const progress = await run(() =>
      ok(
        api.PUT(
          "/api/me/paths/{slug}/topics/{topic}/levels/{depth}",
          params(topic, depth),
        ),
      ),
    );
    if (!progress) return;
    const title = nodes.find((node) => node.slug === topic)?.title[lang] ?? "";
    const next = before ? newlyAvailable(nodes, before, progress) : null;
    const nextLine = next
      ? t("my-roadmap:complete.toast.next", {
          topic:
            next.kind === "fork"
              ? t("my-roadmap:continue.fork")
              : next.title[lang],
        })
      : t("my-roadmap:complete.toast.optional");
    toast.show({
      message: `${t("my-roadmap:complete.toast.title", {
        topic: title,
        depth: t(`design-system:depth.${depth}`),
      })} ${nextLine}`,
      action: {
        label: t("my-roadmap:undo.label"),
        onAction: () => {
          void undo(topic, depth);
        },
      },
    });
  };

  const choose = async (fork: string, branch: string) => {
    const progress = await run(() =>
      ok(
        api.PUT("/api/me/paths/{slug}/forks/{fork}/choice", {
          params: { path: { slug: pathSlug, fork } },
          body: { topic: branch },
        }),
      ),
    );
    return progress ? branch : null;
  };

  return { busy, complete, undo, choose };
}
