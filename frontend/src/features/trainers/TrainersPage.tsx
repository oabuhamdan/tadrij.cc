/** The public Trainers directory (P09): a filter by specialty (kept in `?specialty=`) over a card per trainer. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import { Button, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { parseSpecialty, type Specialty } from "./specialtyParam";
import { SpecialtyFilter } from "./SpecialtyFilter";
import { TrainerCard } from "./TrainerCard";
import styles from "./TrainersPage.module.css";
import { useTrainerCards } from "./useTrainerCards";

export function TrainersPage() {
  const { t } = useTranslation();
  usePageTitle(t("trainers:pageTitle"));
  const [params, setParams] = useSearchParams();
  const specialty = parseSpecialty(params.get("specialty"));
  const choose = (next: Specialty | undefined) => {
    setParams(next ? { specialty: next } : {}, { replace: true });
  };

  return (
    <SiteLayout active="trainers" back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("trainers:crumb")}>
      <div className={styles.page}>
        <div className={styles.intro}>
          <h1 className={styles.title}>{t("trainers:heading")}</h1>
          <p className={styles.lead}>{t("trainers:intro")}</p>
        </div>
        <SpecialtyFilter value={specialty} onChange={choose} />
        <Directory specialty={specialty} onShowAll={() => { choose(undefined); }} />
      </div>
    </SiteLayout>
  );
}

/** The cards and their loading, error and empty states. */
function Directory({ specialty, onShowAll }: { specialty: Specialty | undefined; onShowAll: () => void }) {
  const { t } = useTranslation();
  const query = useTrainerCards(specialty);

  if (query.isPending) return <LoadingState label={t("trainers:loading")} />;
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
        primaryAction={<Button onClick={onShowAll}>{t("trainers:empty.showAll")}</Button>}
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
