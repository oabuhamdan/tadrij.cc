/** The profile's body sections: the owned paths, About and the topics of the owned paths. Empty sections are not drawn. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { TrainerLivesAside } from "../live/TrainerLivesAside";
import { OwnedPathCard } from "./OwnedPathCard";
import styles from "./TrainerSections.module.css";
import type { TrainerProfileData } from "./useTrainerProfile";

/** The profile lists only the main topics; the map of each owned path has all of them. */
const MAX_TOPICS = 6;

export function TrainerSections({ trainer }: { trainer: TrainerProfileData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const allTopics = trainer.owned_paths.flatMap((path) => path.topics);
  const topics = allTopics.slice(0, MAX_TOPICS);
  const hiddenTopics = allTopics.length - topics.length;

  return (
    <div className={styles.container}>
      <div className={styles.column}>
        {trainer.owned_paths.length > 0 ? (
          <section className={styles.block} aria-labelledby="owned-heading">
            <h2 id="owned-heading" className={styles.heading}>
              {t("trainers:profile.ownedPaths", {
                count: trainer.owned_paths.length,
              })}
            </h2>
            {trainer.owned_paths.map((path) => (
              <OwnedPathCard key={path.slug} path={path} />
            ))}
          </section>
        ) : null}
        {trainer.bio ? (
          <section className={styles.panel} aria-labelledby="about-heading">
            <h2 id="about-heading" className={styles.heading}>
              {t("trainers:profile.about")}
            </h2>
            <p className={styles.bio}>{trainer.bio[lang]}</p>
          </section>
        ) : null}
        {topics.length > 0 ? (
          <section className={styles.panel} aria-labelledby="topics-heading">
            <h2 id="topics-heading" className={styles.heading}>
              {t("trainers:profile.topics")}
            </h2>
            <ul className={styles.topics}>
              {topics.map((topic) => (
                <li key={topic.slug} className={styles.topic}>
                  {topic.title[lang]}
                </li>
              ))}
              {hiddenTopics > 0 ? <li className={styles.topic}>{t("trainers:profile.moreTopics", { count: hiddenTopics })}</li> : null}
            </ul>
          </section>
        ) : null}
      </div>
      <TrainerLivesAside trainer_slug={trainer.slug} />
    </div>
  );
}
