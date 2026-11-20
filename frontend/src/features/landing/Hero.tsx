/** The hero (P01): headline, intro, two actions, the who-is-here line and the drawn trail with its floating cards. */
import { Trans, useTranslation } from "react-i18next";
import { roadmapPath } from "../../app/shell";
import { Avatar, ButtonLink, MapIcon } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { HeroArt } from "./HeroArt";
import styles from "./Hero.module.css";
import { MainActionButton } from "./MainActionButton";
import type { LandingStats } from "./useLandingStats";
import type { PathCardData } from "./useOpenPaths";

interface HeroProps {
  /** Undefined while loading or when the call failed: the who-is-here line is then left out. */
  stats: LandingStats | undefined;
  paths: PathCardData[];
}

const MAX_FACES = 4;

export function Hero({ stats, paths }: HeroProps) {
  const { t } = useTranslation("landing");
  const { lang } = useLanguage();
  const first = paths[0];
  const owners = uniqueOwners(paths).slice(0, MAX_FACES);

  return (
    <section className={styles.hero} aria-labelledby="home-title">
      <div className={styles.inner}>
        <div className={styles.text}>
          <h1 id="home-title" className={`${styles.title} ${styles.rise}`}>
            {t("hero.title")}
          </h1>
          <p className={`${styles.intro} ${styles.rise}`}>{t("hero.intro")}</p>
          <div className={`${styles.actions} ${styles.rise}`}>
            <MainActionButton variant="primary" />
            {first ? (
              <ButtonLink to={roadmapPath(first.slug)} variant="secondary" icon={<MapIcon />}>
                {t("hero.seeMap", { title: first.title[lang] })}
              </ButtonLink>
            ) : null}
          </div>
          {stats && stats.live_paths > 0 ? (
            <div className={`${styles.who} ${styles.rise}`}>
              {owners.length > 0 ? (
                <span className={styles.faces} aria-hidden="true">
                  {owners.map((owner) => (
                    <span key={owner.slug} className={styles.ring}>
                      <Avatar
                        name={owner.name[lang]}
                        size={44}
                        decorative
                        portrait={owner.portrait ?? undefined}
                        photoUrl={owner.photo_url}
                      />
                    </span>
                  ))}
                </span>
              ) : null}
              <span className={styles.whoText}>
                <Trans
                  t={t}
                  i18nKey="hero.who"
                  values={{
                    trainers: t("count.trainers", { count: stats.trainers }),
                    paths: t("count.openPaths", { count: stats.live_paths }),
                  }}
                  components={{ strong: <strong /> }}
                />
              </span>
            </div>
          ) : null}
        </div>
        <HeroArt />
      </div>
    </section>
  );
}

/** Each owner once, in the order of the paths. */
function uniqueOwners(paths: PathCardData[]) {
  const seen = new Set<string>();
  const owners: NonNullable<PathCardData["owner"]>[] = [];
  for (const path of paths) {
    if (!path.owner || seen.has(path.owner.slug)) continue;
    seen.add(path.owner.slug);
    owners.push(path.owner);
  }
  return owners;
}
