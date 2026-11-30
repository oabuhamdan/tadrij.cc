/**
 * The owner-panel frame for an admin without the owner panel (admin-content spec, feature 5): the
 * path comes from `?path=` (well-formed, else the "choose a path" state), the back link goes to
 * "Paths and owners" and the crumb is the path title. No owned-path list is read and there is no picker.
 */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PanelLayout, PANEL_PATHS, type PanelBadges, type PanelItemKey } from "../../app/shell";
import { ApiError } from "../../api/ApiError";
import { ButtonLink, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { chooseSlug } from "./chooseSlug";
import { useAdminPathTitle } from "./useAdminPathTitle";

interface AdminPathFrameProps {
  active: PanelItemKey<"owner">;
  badges?: PanelBadges<"owner">;
  children: (slug: string) => ReactNode;
}

export function AdminPathFrame({ active, badges, children }: AdminPathFrameProps) {
  const { t } = useTranslation("owner-panel");
  const [params] = useSearchParams();
  const slug = chooseSlug([], params.get("path"), true);
  const back = { to: PANEL_PATHS.admin.paths, label: t("admin-paths:page.title") };
  const title = useAdminPathTitle(slug);
  const { lang } = useLanguage();

  if (slug === null) {
    return (
      <PanelLayout panel="owner" active={active} back={back} badges={badges}>
        <EmptyState
          title={t("admin.choose.title")}
          body={t("admin.choose.body")}
          primaryAction={<ButtonLink to={back.to}>{back.label}</ButtonLink>}
        />
      </PanelLayout>
    );
  }
  return (
    <PanelLayout panel="owner" active={active} back={back} crumb={title.data?.title[lang]} badges={badges}>
      {title.isPending ? <LoadingState label={t("admin.loading")} /> : null}
      {title.isError ? (
        <ErrorState
          title={t("admin.error.title")}
          body={title.error instanceof ApiError && title.error.status === 404 ? title.error.message : t("admin.error.body")}
          onRetry={() => void title.refetch()}
        />
      ) : null}
      {title.data ? children(slug) : null}
    </PanelLayout>
  );
}
