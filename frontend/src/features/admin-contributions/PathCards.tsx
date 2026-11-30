/** Review speed per live path (A05 cards): owner, accepted, waiting, days to review, acceptance bar, slow-queue warning. */
import { useTranslation } from "react-i18next";
import { EmptyState, ErrorState, LoadingState } from "../../design-system";
import { PathCard } from "./PathCard";
import styles from "./PathCards.module.css";
import { useContribCards } from "./useContribCards";

export function PathCards({ enabled }: { enabled: boolean }) {
  const { t } = useTranslation("admin-contributions");
  const query = useContribCards(enabled);
  if (query.isPending) return <LoadingState label={t("cards.loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        headingLevel={2}
        title={t("cards.error.title")}
        body={t("cards.error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (query.data.items.length === 0) {
    return <EmptyState headingLevel={2} title={t("cards.empty.title")} body={t("cards.empty.body")} />;
  }
  return (
    <ul className={styles.grid} aria-label={t("cards.label")}>
      {query.data.items.map((card) => (
        <PathCard key={card.slug} card={card} />
      ))}
    </ul>
  );
}
