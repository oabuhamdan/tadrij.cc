/** `/missing-arabic`: every resource our live paths link to that exists only in English, grouped by path, with a call to make the Arabic version. */
import { useTranslation } from "react-i18next";
import { HOME_PATH, PUBLIC_PATHS, SiteLayout, usePageTitle } from "../../app/shell";
import { Button, ButtonLink, Card, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { useSiteSections } from "../site-sections/useSiteSections";
import { groupByPath } from "./groupByPath";
import styles from "./MissingArabic.module.css";
import { PathGroupCard } from "./PathGroupCard";
import { useMissingArabic } from "./useMissingArabic";

export function MissingArabicPage() {
  const { t } = useTranslation("missing-arabic");
  const { isVisible } = useSiteSections();
  const title = t("title");
  usePageTitle(title, { description: t("description") });

  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("back") }} crumb={title}>
      <div className={styles.page}>
        <header className={styles.hero}>
          <h1 className={styles.title}>{title}</h1>
          <p className={styles.intro}>{t("intro")}</p>
          <Card className={styles.help}>
            <strong className={styles.helpTitle}>{t("help.title")}</strong>
            <p className={styles.helpBody}>{t("help.body")}</p>
            {isVisible("contact") ? (
              <ButtonLink to={PUBLIC_PATHS.contact} arrow>
                {t("help.action")}
              </ButtonLink>
            ) : null}
          </Card>
        </header>
        <Resources canContribute={isVisible("community")} />
      </div>
    </SiteLayout>
  );
}

/** The count and the groups, with loading, error and empty states. */
function Resources({ canContribute }: { canContribute: boolean }) {
  const { t } = useTranslation("missing-arabic");
  const query = useMissingArabic();

  if (query.isPending) return <LoadingState label={t("loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("error.title")}
        body={t("error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  const total = query.data.pages[0]?.total ?? 0;
  if (total === 0) {
    return <EmptyState illustration="trail" title={t("empty.title")} body={t("empty.body")} />;
  }
  const groups = groupByPath(query.data.pages.flatMap((page) => page.items));
  return (
    <section aria-label={t("list")} className={styles.results}>
      <p className={styles.count} role="status">
        {t("count", { count: total })}
      </p>
      <ul className={styles.groups}>
        {groups.map((group) => (
          <li key={group.path.slug}>
            <PathGroupCard group={group} canContribute={canContribute} />
          </li>
        ))}
      </ul>
      {query.hasNextPage ? (
        <div className={styles.more}>
          <Button
            variant="secondary"
            disabled={query.isFetchingNextPage}
            onClick={() => void query.fetchNextPage()}
          >
            {t("loadMore")}
          </Button>
        </div>
      ) : null}
    </section>
  );
}
