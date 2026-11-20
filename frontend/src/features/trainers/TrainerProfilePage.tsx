/** The public trainer profile (P10) at `/trainers/:slug`; an unknown slug shows the shared not-found page. */
import { useTranslation } from "react-i18next";
import { useParams } from "react-router";
import { ApiError } from "../../api/ApiError";
import { NotFoundPage } from "../../app/NotFoundPage";
import { SiteLayout, usePageTitle } from "../../app/shell";
import { ErrorState, LoadingState } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { TrainerHeader } from "./TrainerHeader";
import { TrainerSections } from "./TrainerSections";
import { useTrainerProfile } from "./useTrainerProfile";
import type { TrainerProfileData } from "./useTrainerProfile";

export function TrainerProfilePage() {
  const { slug = "" } = useParams();
  const query = useTrainerProfile(slug);
  if (
    query.isError &&
    query.error instanceof ApiError &&
    query.error.status === 404
  )
    return <NotFoundPage />;
  return <Frame trainer={query.data} state={query} />;
}

interface FrameProps {
  trainer: TrainerProfileData | undefined;
  state: ReturnType<typeof useTrainerProfile>;
}

/** The shell around the profile and its loading and error states. */
function Frame({ trainer, state }: FrameProps) {
  const { t } = useTranslation();
  const name = useLocalized(trainer?.name ?? { ar: "", en: "" });
  usePageTitle(
    trainer
      ? t("trainers:profile.pageTitle", { name })
      : t("trainers:pageTitle"),
  );

  return (
    <SiteLayout
      active="trainers"
      back={{ to: "/trainers", label: t("trainers:crumb") }}
      crumb={trainer ? name : undefined}
    >
      {trainer ? (
        <>
          <TrainerHeader trainer={trainer} />
          <TrainerSections trainer={trainer} />
        </>
      ) : state.isError ? (
        <ErrorState
          title={t("trainers:profile.error.title")}
          body={t("trainers:profile.error.body")}
          onRetry={() => void state.refetch()}
        />
      ) : (
        <LoadingState label={t("trainers:profile.loading")} />
      )}
    </SiteLayout>
  );
}
