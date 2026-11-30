/** The public Trainers directory (P09): a filter by field (kept in `?field=`) over a card per trainer. */
import { useTranslation } from "react-i18next";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import { Button, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { FieldChips } from "../fields/FieldChips";
import { useFieldFilter, type FieldFilter } from "../fields/useFieldFilter";
import { TrainerCard } from "./TrainerCard";
import styles from "./TrainersPage.module.css";
import { useTrainerCards } from "./useTrainerCards";

export function TrainersPage() {
  const { t } = useTranslation();
  usePageTitle(t("trainers:pageTitle"));
  const filter = useFieldFilter();

  return (
    <SiteLayout active="trainers" back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("trainers:crumb")}>
      <div className={styles.page}>
        <div className={styles.intro}>
          <h1 className={styles.title}>{t("trainers:heading")}</h1>
          <p className={styles.lead}>{t("trainers:intro")}</p>
        </div>
        {filter.chips.length > 0 ? (
          <FieldChips fields={filter.chips} value={filter.selected} onChange={filter.choose} />
        ) : null}
        <Directory filter={filter} />
      </div>
    </SiteLayout>
  );
}

/** The cards and their loading, error and empty states. */
function Directory({ filter }: { filter: FieldFilter }) {
  const { t } = useTranslation();
  const query = useTrainerCards(filter.selected, !filter.pending);

  if (filter.pending || query.isPending) return <LoadingState label={t("trainers:loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("trainers:error.title")}
        body={t("trainers:error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (query.data.items.length === 0) {
    return (
      <EmptyState
        illustration="trail"
        title={t("trainers:empty.title")}
        body={t("trainers:empty.body")}
        primaryAction={<Button
            onClick={() => {
              filter.choose(undefined);
            }}
          >{t("trainers:empty.showAll")}</Button>}
      />
    );
  }
  return (
    <ul className={styles.grid} aria-label={t("trainers:list")}>
      {query.data.items.map((trainer) => (
        <li key={trainer.slug} className={styles.item}>
          <TrainerCard trainer={trainer} />
        </li>
      ))}
    </ul>
  );
}
