/** The "Missing in Arabic" tab of a path page: that path's English-only resources by topic, a call to help and a link to the full page. */
import type { UseInfiniteQueryResult, InfiniteData } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS } from "../../app/shell";
import { Button } from "../../design-system";
import groupStyles from "./Groups.module.css";
import { TopicBlocks } from "./Groups";
import styles from "./MissingArabic.module.css";
import type { MissingArabicItem } from "./useMissingArabic";

type Query = UseInfiniteQueryResult<
  InfiniteData<{ items: MissingArabicItem[]; total: number }>
>;

export function PathMissingArabic({ query }: { query: Query }) {
  const { t } = useTranslation("missing-arabic");
  if (!query.data) return null;
  const total = query.data.pages[0]?.total ?? 0;
  const items = query.data.pages.flatMap((page) => page.items);
  return (
    <div className={styles.pathPanel}>
      <p className={styles.pathIntro}>{t("path.intro", { count: total })}</p>
      <TopicBlocks items={items} />
      {query.hasNextPage ? (
        <Button variant="secondary" disabled={query.isFetchingNextPage} onClick={() => void query.fetchNextPage()}>
          {t("loadMore")}
        </Button>
      ) : null}
      <Link to={PUBLIC_PATHS["missing-arabic"]} className={groupStyles.contribute}>
        {t("path.all")}
      </Link>
    </div>
  );
}
