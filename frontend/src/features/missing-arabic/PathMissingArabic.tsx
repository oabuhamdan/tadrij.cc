/** On a path's page: the English-only resources of that path by topic, with a link to the full page; draws nothing while loading, on error or when none is missing. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Button, Card } from "../../design-system";
import { PUBLIC_PATHS } from "../../app/shell";
import { useSiteSections } from "../site-sections/useSiteSections";
import groupStyles from "./Groups.module.css";
import { TopicBlocks } from "./Groups";
import styles from "./MissingArabic.module.css";
import { useMissingArabic } from "./useMissingArabic";

export function PathMissingArabic({ pathSlug }: { pathSlug: string }) {
  const { isVisible } = useSiteSections();
  if (!isVisible("missing-arabic")) return null;
  return <Resources pathSlug={pathSlug} />;
}

/** Fetches only once the section is known to be visible. */
function Resources({ pathSlug }: { pathSlug: string }) {
  const { t } = useTranslation("missing-arabic");
  const query = useMissingArabic(pathSlug);
  if (!query.data || query.data.pages[0]?.total === 0) return null;
  const total = query.data.pages[0]?.total ?? 0;
  const items = query.data.pages.flatMap((page) => page.items);
  return (
    <section className={styles.pathSection} aria-labelledby="path-missing-title">
      <h2 id="path-missing-title" className={styles.pathTitle}>
        {t("path.title")}
      </h2>
      <p className={styles.pathIntro}>{t("path.intro", { count: total })}</p>
      <Card className={groupStyles.card}>
        <TopicBlocks items={items} />
        {query.hasNextPage ? (
          <Button variant="secondary" disabled={query.isFetchingNextPage} onClick={() => void query.fetchNextPage()}>
            {t("loadMore")}
          </Button>
        ) : null}
      </Card>
      <div className={styles.pathFoot}>
        <Link to={PUBLIC_PATHS["missing-arabic"]} className={groupStyles.contribute}>
          {t("path.all")}
        </Link>
      </div>
    </section>
  );
}
