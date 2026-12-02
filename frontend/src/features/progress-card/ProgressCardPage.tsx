/**
 * The public progress card `/p/:token` (spec feature 3; no screen in the design, so it reuses the
 * map header look with design-system parts): headline with the first name, path and level, the
 * field, a link to start the path, the Share menu and the note that only a first name is shown.
 * States: skeleton, unavailable (404, also after the learner turned the card off), error with retry.
 */
import { useTranslation } from "react-i18next";
import { useParams } from "react-router";
import { PUBLIC_PATHS, SiteLayout, usePageTitle } from "../../app/shell";
import { ButtonLink, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { PageShareMenu } from "../share/ShareMenu";
import styles from "./ProgressCardPage.module.css";
import type { PublicCard } from "./types";
import { isCardNotFound, useProgressCard } from "./useProgressCard";

export function ProgressCardPage() {
  const { t } = useTranslation();
  const { token = "" } = useParams();
  const query = useProgressCard(token);
  const heading = useHeading(query.data);
  usePageTitle(heading, { noindex: true });

  return (
    <SiteLayout back={{ to: PUBLIC_PATHS.roadmaps, label: t("progress-card:back") }}>
      <div className={styles.page}>
        <PageBody query={query} heading={heading} />
      </div>
    </SiteLayout>
  );
}

/** The headline sentence: the level reached, or the percent before a level is complete. */
function useHeading(card: PublicCard | undefined): string | undefined {
  const { t } = useTranslation();
  const path = useLocalized(card?.path.title ?? { ar: "", en: "" });
  if (!card) return undefined;
  const base = { name: card.first_name, path };
  if (card.reached_depth === null) return t("progress-card:card.percentHeadline", { ...base, count: card.percent });
  return t("progress-card:card.reachedHeadline", { ...base, level: t(`design-system:depth.${card.reached_depth}`) });
}

function PageBody({ query, heading }: { query: ReturnType<typeof useProgressCard>; heading: string | undefined }) {
  const { t } = useTranslation();
  if (query.isPending) return <LoadingState label={t("progress-card:loading")} />;
  if (query.isError) {
    if (isCardNotFound(query.error)) {
      return (
        <EmptyState
          headingLevel={1}
          title={t("progress-card:unavailable.title")}
          body={t("progress-card:unavailable.body")}
          primaryAction={<ButtonLink to={PUBLIC_PATHS.roadmaps}>{t("progress-card:unavailable.link")}</ButtonLink>}
        />
      );
    }
    return (
      <ErrorState
        headingLevel={2}
        title={t("progress-card:error.title")}
        body={t("progress-card:error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  return <Card card={query.data} heading={heading ?? ""} />;
}

function Card({ card, heading }: { card: PublicCard; heading: string }) {
  const { t } = useTranslation();
  const path = useLocalized(card.path.title);
  const field = useLocalized(card.field.name);
  return (
    <article className={styles.card} aria-labelledby="progress-card-heading">
      <p className={styles.field}>{field}</p>
      <h1 id="progress-card-heading" className={styles.heading}>{heading}</h1>
      {card.reached_depth !== null ? (
        <p className={styles.percent}>{t("progress-card:card.percent", { count: card.percent })}</p>
      ) : null}
      <div className={styles.actions}>
        <ButtonLink to={`/roadmaps/${card.path.slug}`} arrow>
          {t("progress-card:card.start")}
          <span className="visually-hidden"> {path}</span>
        </ButtonLink>
        <PageShareMenu text={heading} subject={path} />
      </div>
      <p className={styles.note}>{t("progress-card:card.note")}</p>
    </article>
  );
}
