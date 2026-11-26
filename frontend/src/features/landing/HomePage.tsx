/** The public Home page (P01): hero, numbers, open paths, questions and the closing call to action. */
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { SiteLayout } from "../../app/shell";
import { ClosingCta } from "./ClosingCta";
import { CommunitySection } from "./CommunitySection";
import { Faq } from "./Faq";
import { Hero } from "./Hero";
import styles from "./HomePage.module.css";
import { OpenPaths } from "./OpenPaths";
import { RoutePicker } from "./RoutePicker";
import { StatsStrip } from "./StatsStrip";
import { useLandingStats } from "./useLandingStats";
import { useOpenPaths } from "./useOpenPaths";

export function HomePage() {
  const { t } = useTranslation("landing");
  const stats = useLandingStats();
  const paths = useOpenPaths();
  const title = t("pageTitle");
  useEffect(() => {
    document.title = title;
  }, [title]);

  return (
    <SiteLayout>
      <Hero stats={stats.data} paths={paths.data ?? []} />
      <StatsStrip query={stats} />
      <div className={styles.sections}>
        <RoutePicker query={paths} />
        <OpenPaths query={paths} />
        <CommunitySection />
        <Faq />
        <ClosingCta />
      </div>
    </SiteLayout>
  );
}
