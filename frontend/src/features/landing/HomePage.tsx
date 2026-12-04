/** The public Home page (P01): hero, numbers, open paths, questions and the closing call to action. */
import { useTranslation } from "react-i18next";
import { useSiteSections } from "../site-sections/useSiteSections";
import { SiteLayout, usePageTitle } from "../../app/shell";
import { SponsorBand } from "../sponsors/SponsorBand";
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
  const { isVisible } = useSiteSections();
  usePageTitle(t("pageTitle"));

  return (
    <SiteLayout>
      <Hero stats={stats.data} paths={paths.data ?? []} />
      <StatsStrip query={stats} showTrainers={isVisible("trainers")} />
      <div className={styles.sections}>
        <RoutePicker query={paths} />
        <OpenPaths query={paths} />
        <SponsorBand />
        {isVisible("community") ? <CommunitySection /> : null}
        <Faq showContribute={isVisible("community")} />
        <ClosingCta />
      </div>
    </SiteLayout>
  );
}
