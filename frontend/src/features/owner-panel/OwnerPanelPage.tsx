/**
 * The frame of every owner-panel page (items 14, 15, 17): the shell's owner `PanelLayout` (its guard
 * shows the sign-in prompt to a visitor and "no access" to a student), the owned-path list, the
 * `?path=` choice with the picker when there are several, and the loading, error and "you own no
 * path" states. `children` receives the chosen path's slug.
 */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PanelLayout, useViewer, type BackLink, type PanelItemKey } from "../../app/shell";
import { EmptyState, ErrorState, LoadingState } from "../../design-system";
import { ApiError } from "../../api/ApiError";
import { PathPicker } from "./PathPicker";
import { useOwnerPaths } from "./useOwnerPaths";

interface OwnerPanelPageProps {
  active: PanelItemKey<"owner">;
  back?: BackLink;
  crumb?: string;
  children: (slug: string) => ReactNode;
}

export function OwnerPanelPage({ active, back, crumb, children }: OwnerPanelPageProps) {
  const { t } = useTranslation("owner-panel");
  const { viewer } = useViewer();
  const [params, setParams] = useSearchParams();
  const paths = useOwnerPaths(viewer?.panels.includes("owner") ?? false);
  const items = paths.data?.items ?? [];
  const requested = params.get("path");
  const chosen = items.find((path) => path.slug === requested) ?? items[0];
  // An admin who owns nothing gets 403 here: the same "you own no path" state.
  const ownsNothing = (paths.data && items.length === 0) || (paths.error instanceof ApiError && paths.error.status === 403);

  function choose(slug: string): void {
    const next = new URLSearchParams(params);
    next.set("path", slug);
    next.delete("topic");
    next.delete("level");
    setParams(next, { replace: true });
  }

  return (
    <PanelLayout panel="owner" active={active} back={back} crumb={crumb}>
      {paths.isPending && !ownsNothing ? <LoadingState label={t("loading")} /> : null}
      {ownsNothing ? <EmptyState title={t("none.title")} body={t("none.body")} /> : null}
      {paths.isError && !ownsNothing ? (
        <ErrorState title={t("error.title")} body={t("error.body")} onRetry={() => void paths.refetch()} />
      ) : null}
      {chosen ? (
        <>
          <PathPicker paths={items} selected={chosen.slug} onSelect={choose} />
          {children(chosen.slug)}
        </>
      ) : null}
    </PanelLayout>
  );
}
