/** `/missing-arabic`: every resource our live paths link to that exists only in English, grouped by path, by topic or both, with a call to make the Arabic version. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { HOME_PATH, PUBLIC_PATHS, SiteLayout, usePageTitle } from "../../app/shell";
import { Button, ButtonLink, Card, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { useSiteSections } from "../site-sections/useSiteSections";
import { MISSING_VIEWS, type MissingView } from "./groupings";
import styles from "./MissingArabic.module.css";
import { MissingGroups } from "./Groups";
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

/** The chosen grouping, kept in the address (`?view=path|topic|both`, "both" when absent or unknown). */
function useView(): [MissingView, (view: MissingView) => void] {
  const [params, setParams] = useSearchParams();
  const asked = params.get("view");
  const view = MISSING_VIEWS.find((option) => option === asked) ?? "both";
  return [
    view,
    (next) => {
      setParams(next === "both" ? {} : { view: next }, { replace: true });
    },
  ];
}

/** Choose how the list is grouped: by path, by topic or path with its topics. */
function ViewSwitch({ value, onChange }: { value: MissingView; onChange: (view: MissingView) => void }) {
  const { t } = useTranslation("missing-arabic");
  return (
    <div role="group" aria-label={t("view.label")} className={styles.views}>
      <span className={styles.viewsLabel} aria-hidden="true">
        {t("view.label")}
      </span>
      {MISSING_VIEWS.map((view) => (
        <button
          key={view}
          type="button"
          aria-pressed={view === value}
          className={`${styles.view} ${view === value ? styles.viewOn : ""}`}
          onClick={() => {
            onChange(view);
          }}
        >
          {t(`view.${view}`)}
        </button>
      ))}
    </div>
  );
}

/** The count, the view switch and the groups, with loading, error and empty states. */
function Resources({ canContribute }: { canContribute: boolean }) {
  const [view, onView] = useView();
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
  const items = query.data.pages.flatMap((page) => page.items);
  return (
    <section aria-label={t("list")} className={styles.results}>
      <p className={styles.count} role="status">
        {t("count", { count: total })}
      </p>
      <ViewSwitch value={view} onChange={onView} />
      <MissingGroups items={items} view={view} canContribute={canContribute} />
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
