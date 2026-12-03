/** The public Roadmaps page (P02): every live and coming-soon path as a card, with the depth switch choosing the hours shown. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import { Alert, Button, DepthSwitch, EmptyState, ErrorState, type Depth } from "../../design-system";
import { FieldChips } from "../fields/FieldChips";
import { useFieldFilter, type FieldFilter } from "../fields/useFieldFilter";
import { parseDepth } from "./depthParam";
import { PathCard } from "./PathCard";
import styles from "./RoadmapsPage.module.css";
import { usePathCards } from "./usePathCards";

export function RoadmapsPage() {
  const { t } = useTranslation();
  usePageTitle(t("roadmaps:pageTitle"));
  const [params, setParams] = useSearchParams();
  const depth = parseDepth(params.get("depth"));
  const filter = useFieldFilter();
  const chooseDepth = (next: Depth) => {
    setParams(
      (current) => {
        const merged = new URLSearchParams(current);
        merged.set("depth", next);
        return merged;
      },
      { replace: true },
    );
  };

  return (
    <SiteLayout active="roadmaps" back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("roadmaps:crumb")}>
      <div className={styles.page}>
        <div className={styles.top}>
          <div className={styles.intro}>
            <h1 className={styles.title}>{t("roadmaps:heading")}</h1>
            <p className={styles.lead}>{t("roadmaps:intro")}</p>
          </div>
          <div className={styles.depth}>
            <span className={styles.depthLabel}>{t("roadmaps:depthLabel")}</span>
            <DepthSwitch value={depth} onChange={chooseDepth} label={t("roadmaps:depthLabel")} />
          </div>
        </div>
        {filter.chips.length > 0 ? (
          <FieldChips fields={filter.chips} value={filter.selected} onChange={filter.choose} />
        ) : null}
        <Catalogue depth={depth} filter={filter} />
      </div>
    </SiteLayout>
  );
}

/** The cards and their loading, error, empty and "show more" states. */
function Catalogue({ depth, filter }: { depth: Depth; filter: FieldFilter }) {
  const { t } = useTranslation();
  const query = usePathCards(filter.selected, !filter.pending);

  if (filter.pending || query.isPending) return <CardTiles label={t("roadmaps:loading")} />;
  if (query.isError && !query.data) {
    return (
      <ErrorState
        title={t("roadmaps:error.title")}
        body={t("roadmaps:error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  const paths = query.data?.pages.flatMap((page) => page.items) ?? [];
  if (paths.length === 0) {
    if (filter.selected) {
      return (
        <EmptyState
          illustration="trail"
          title={t("roadmaps:emptyField.title")}
          body={t("roadmaps:emptyField.body")}
          primaryAction={
            <Button
              onClick={() => {
                filter.choose(undefined);
              }}
            >
              {t("roadmaps:emptyField.showAll")}
            </Button>
          }
        />
      );
    }
    return <EmptyState illustration="trail" title={t("roadmaps:empty.title")} body={t("roadmaps:empty.body")} />;
  }

  return (
    <>
      <ul className={styles.list} aria-label={t("roadmaps:list")}>
        {paths.map((path) => (
          <li key={path.slug}>
            <PathCard path={path} depth={depth} />
          </li>
        ))}
      </ul>
      {query.isFetchNextPageError ? (
        <Alert
          tone="error"
          title={t("roadmaps:showMoreError")}
          action={
            <Button size="sm" variant="secondary" onClick={() => void query.fetchNextPage()}>
              {t("design-system:retry")}
            </Button>
          }
        />
      ) : null}
      {query.hasNextPage && !query.isFetchNextPageError ? (
        <div className={styles.more}>
          <Button
            variant="secondary"
            aria-busy={query.isFetchingNextPage}
            disabled={query.isFetchingNextPage}
            onClick={() => void query.fetchNextPage()}
          >
            {t("roadmaps:showMore")}
          </Button>
        </div>
      ) : null}
    </>
  );
}

const TILE_COUNT = 6;

/** The loading state: grey tiles shaped like the cards (drawing strip, title, lines, footer) and a status line for screen readers. */
function CardTiles({ label }: { label: string }) {
  return (
    <>
      <p role="status" className="visually-hidden">
        {label}
      </p>
      <ul className={styles.list} aria-hidden="true">
        {Array.from({ length: TILE_COUNT }, (_, index) => (
          <li key={index}>
            <div className={styles.tile}>
              <span className={`${styles.bone} ${styles.tileArt}`} />
              <span className={styles.tileText}>
                <span className={styles.bone} style={{ blockSize: 22, inlineSize: "60%" }} />
                <span className={styles.bone} style={{ blockSize: 12 }} />
                <span className={styles.bone} style={{ blockSize: 12, inlineSize: "80%" }} />
                <span className={styles.bone} style={{ blockSize: 40 }} />
              </span>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
