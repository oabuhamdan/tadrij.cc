/** The public session page (P07) at `/live/:slug`; an unknown slug shows the shared not-found page. */
import { useTranslation } from "react-i18next";
import { useParams } from "react-router";
import { ApiError } from "../../api/ApiError";
import { NotFoundPage } from "../../app/NotFoundPage";
import { SiteLayout, usePageTitle } from "../../app/shell";
import { ErrorState, LoadingState } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { SessionDetail } from "./SessionDetail";
import { useLiveSession } from "./useLiveSession";

export function LiveSessionPage() {
  const { slug = "" } = useParams();
  const { t } = useTranslation();
  const query = useLiveSession(slug);
  const title = useLocalized(query.data?.title ?? { ar: "", en: "" });
  usePageTitle(query.data ? title : t("live:pageTitle"));
  if (query.error instanceof ApiError && query.error.status === 404)
    return <NotFoundPage />;

  return (
    <SiteLayout
      active="live"
      back={{ to: "/live", label: t("live:crumb") }}
      crumb={query.data ? title : undefined}
    >
      {query.data ? (
        <SessionDetail session={query.data} refetch={query.refetch} />
      ) : query.isError ? (
        <ErrorState
          title={t("live:session.error.title")}
          body={t("live:session.error.body")}
          onRetry={() => void query.refetch()}
        />
      ) : (
        <LoadingState label={t("live:session.loading")} />
      )}
    </SiteLayout>
  );
}
