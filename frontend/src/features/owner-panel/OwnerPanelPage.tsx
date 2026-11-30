/**
 * The frame of every owner-panel page (items 14, 15, 17): the shell's owner `PanelLayout` (its guard
 * shows the sign-in prompt to a visitor and "no access" to a student), the owned-path list, the
 * `?path=` choice with the picker when there are several, and the loading, error and "you own no
 * path" states. `children` receives the chosen path's slug.
 */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PanelLayout, useViewer, type BackLink, type PanelBadges, type PanelItemKey } from "../../app/shell";
import { EmptyState, ErrorState, LoadingState } from "../../design-system";
import { ApiError } from "../../api/ApiError";
import { chooseSlug } from "./chooseSlug";
import { AdminPathFrame } from "./AdminPathFrame";
import { PathPicker } from "./PathPicker";
import { useOwnerPaths } from "./useOwnerPaths";

interface OwnerPanelPageProps {
  active: PanelItemKey<"owner">;
  back?: BackLink;
  crumb?: string;
  badges?: PanelBadges<"owner">;
  children: (slug: string) => ReactNode;
}

export function OwnerPanelPage({ active, back, crumb, badges, children }: OwnerPanelPageProps) {
  const { t } = useTranslation("owner-panel");
  const { viewer } = useViewer();
  const [params, setParams] = useSearchParams();
  const hasOwnerPanel = viewer?.panels.includes("owner") ?? false;
  const isAdmin = viewer?.panels.includes("admin") ?? false;
  // An admin without the owner panel owns nothing: the request would only answer 403, so it is not sent.
  const paths = useOwnerPaths(hasOwnerPanel);
  const items = paths.data?.items ?? [];
  const chosen = hasOwnerPanel && paths.isPending ? null : chooseSlug(items, params.get("path"), isAdmin);
  // An owner-less admin never gets here (`AdminPathFrame`); a 403 means the account owns no path.
  const ownsNothing =
    (paths.data && items.length === 0) || (paths.error instanceof ApiError && paths.error.status === 403);
  const showEmpty = ownsNothing && chosen === null;

  if (isAdmin && !hasOwnerPanel) return <AdminPathFrame active={active} badges={badges}>{children}</AdminPathFrame>;

  function choose(slug: string): void {
    const next = new URLSearchParams(params);
    next.set("path", slug);
    next.delete("topic");
    next.delete("level");
    setParams(next, { replace: true });
  }

  return (
    <PanelLayout panel="owner" active={active} back={back} crumb={crumb} badges={badges}>
      {paths.isPending && !ownsNothing ? <LoadingState label={t("loading")} /> : null}
      {showEmpty ? <EmptyState title={t("none.title")} body={t("none.body")} /> : null}
      {paths.isError && !ownsNothing ? (
        <ErrorState title={t("error.title")} body={t("error.body")} onRetry={() => void paths.refetch()} />
      ) : null}
      {chosen ? (
        <>
          <PathPicker paths={items} selected={chosen} onSelect={choose} />
          {children(chosen)}
        </>
      ) : null}
    </PanelLayout>
  );
}
