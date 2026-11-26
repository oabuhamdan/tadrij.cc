/** The ending (S01 step 5): the suggested path with its audience and hours line, map preview and owner. */
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, ok } from "../../api/client";
import {
  ButtonLink,
  EmptyState,
  ErrorState,
  LoadingState,
  type Depth,
} from "../../design-system";
import { PUBLIC_PATHS } from "../../app/shell";
import { useLocalized } from "../../i18n/localized";
import type { PathMapData } from "../roadmap-map/mapTypes";
import { OwnerRow } from "./OwnerRow";
import { RoutePreview } from "./RoutePreview";
import styles from "./SuggestionStep.module.css";
import questionStyles from "./Question.module.css";
import type { OnboardingResult } from "./useSaveOnboarding";

type Suggestion = NonNullable<OnboardingResult["suggestion"]>;

function Suggested({
  path,
  matched,
  depth,
}: {
  path: PathMapData;
  matched: boolean;
  depth: Depth;
}) {
  const { t } = useTranslation("onboarding");
  const { t: tShared } = useTranslation("design-system");
  const title = useLocalized(path.title);
  return (
    <div className={styles.stack}>
      <span className={questionStyles.footnote}>{t("suggestion.label")}</span>
      <h1 className={questionStyles.heading}>{title}</h1>
      {matched ? null : (
        <p className={styles.soon}>{t("suggestion.soon", { title })}</p>
      )}
      <p className={styles.line}>
        {t(`suggestion.audience.${path.audience}`)}{" "}
        {t("suggestion.goalLine", {
          depth: tShared(`depth.${depth}`),
          hours: t("suggestion.hours", { count: path.hours[depth] }),
        })}
      </p>
      <RoutePreview nodes={path.nodes} topicCount={path.topic_count} />
      <OwnerRow owner={path.owner} />
    </div>
  );
}

/** Loads the suggested path's map (same cache key as the map page) and draws it. */
function SuggestedPath({
  suggestion,
  depth,
}: {
  suggestion: Suggestion;
  depth: Depth;
}) {
  const { t } = useTranslation("onboarding");
  const query = useQuery({
    queryKey: ["path-map", suggestion.slug],
    queryFn: () =>
      ok(
        api.GET("/api/paths/{slug}/map", {
          params: { path: { slug: suggestion.slug } },
        }),
      ),
  });
  if (query.isPending) return <LoadingState />;
  if (query.isError)
    return (
      <ErrorState
        title={t("suggestion.errorTitle")}
        body={t("suggestion.errorBody")}
        onRetry={() => void query.refetch()}
        headingLevel={2}
      />
    );
  return (
    <Suggested path={query.data} matched={suggestion.matched} depth={depth} />
  );
}

export function SuggestionStep({
  suggestion,
  depth,
}: {
  suggestion: OnboardingResult["suggestion"];
  depth: Depth;
}) {
  const { t } = useTranslation("onboarding");
  if (suggestion)
    return <SuggestedPath suggestion={suggestion} depth={depth} />;
  return (
    <EmptyState
      title={t("suggestion.noneTitle")}
      body={t("suggestion.noneBody")}
      headingLevel={1}
      primaryAction={
        <ButtonLink to={PUBLIC_PATHS.roadmaps}>
          {t("suggestion.browse")}
        </ButtonLink>
      }
    />
  );
}
