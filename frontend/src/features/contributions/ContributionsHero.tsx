/** P13 hero: title, intro, "Suggest a resource" (sign-in for a visitor, the dialog for a student), "Open the map" and the real stat tiles. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { roadmapPath, useViewer } from "../../app/shell";
import { Button, ButtonLink } from "../../design-system";
import { useCountUp } from "../../design-system/useCountUp";
import { useLanguage } from "../../i18n/useLanguage";
import { ContributeDialog } from "./ContributeDialog";
import styles from "./ContributionsHero.module.css";
import type { PathOverviewData } from "./usePathOverview";
import { useAccountHref } from "./useAccountHref";

interface ContributionsHeroProps {
  pathSlug: string;
  pathTitle: string;
  stats: PathOverviewData["stats"];
}

export function ContributionsHero({
  pathSlug,
  pathTitle,
  stats,
}: ContributionsHeroProps) {
  const { t } = useTranslation("contributions");
  const { viewer } = useViewer();
  const signInHref = useAccountHref("signIn");
  const [dialogOpen, setDialogOpen] = useState(false);
  const isStudent = viewer?.panels.includes("student") ?? false;

  return (
    <section className={styles.hero} aria-labelledby="contributions-title">
      <div className={styles.inner}>
        <div className={styles.text}>
          <h1 id="contributions-title" className={styles.title}>
            {t("page.title", { path: pathTitle })}
          </h1>
          <p className={styles.intro}>{t("page.intro")}</p>
          <div className={styles.actions}>
            {viewer === null ? (
              <ButtonLink to={signInHref} variant="accent">
                {t("page.suggest")}
              </ButtonLink>
            ) : isStudent ? (
              <Button
                variant="accent"
                onClick={() => {
                  setDialogOpen(true);
                }}
              >
                {t("page.suggest")}
              </Button>
            ) : null}
            <Link to={roadmapPath(pathSlug)} className={styles.map}>
              {t("page.openMap")}
            </Link>
          </div>
        </div>
        <ul className={styles.stats}>
          <li>
            <StatTile value={stats.accepted} label={t("page.stats.accepted")} />
          </li>
          <li>
            <StatTile
              value={stats.contributors}
              label={t("page.stats.contributors")}
            />
          </li>
          {stats.review_days === null ? null : (
            <li>
              <div className={styles.tile}>
                <strong className={styles.value}>
                  {t("page.stats.reviewDuration", { count: stats.review_days })}
                </strong>
                <span className={styles.label}>
                  {t("page.stats.reviewLabel")}
                </span>
              </div>
            </li>
          )}
        </ul>
      </div>
      {isStudent ? (
        <ContributeDialog
          open={dialogOpen}
          onClose={() => {
            setDialogOpen(false);
          }}
          initialPath={pathSlug}
        />
      ) : null}
    </section>
  );
}

/** A number that counts up once (Latin digits); screen readers hear the final value. */
function StatTile({ value, label }: { value: number; label: string }) {
  const { lang } = useLanguage();
  const shown = useCountUp(value);
  const format = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  return (
    <div className={styles.tile}>
      <strong className={styles.value}>
        <span aria-hidden="true">{format.format(shown)}</span>
        <span className="visually-hidden">{format.format(value)}</span>
      </strong>
      <span className={styles.label}>{label}</span>
    </div>
  );
}
