/** One trainer of the directory: portrait, name, role, expertise tags and, for a path owner, the amber badge. The whole card opens the profile. */
import { useTranslation } from "react-i18next";
import { Avatar, Card } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import styles from "./TrainerCard.module.css";
import type { TrainerCardData } from "./useTrainerCards";

export function TrainerCard({ trainer }: { trainer: TrainerCardData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const name = useLocalized(trainer.name);
  const role = useLocalized(trainer.role);
  const paths = trainer.owned_paths.map((path) => path.title[lang]);
  const list = new Intl.ListFormat(lang, { type: "conjunction" }).format(paths);

  return (
    <Card to={`/trainers/${trainer.slug}`} className={styles.card}>
      <span className={styles.head}>
        <Avatar name={name} size={72} decorative portrait={trainer.portrait ?? undefined} photoUrl={trainer.photo_url} />
        <span className={styles.who}>
          <strong className={styles.name}>{name}</strong>
          <span className={styles.role}>{role}</span>
        </span>
      </span>
      {trainer.expertise.length > 0 ? (
        <span className={styles.tags}>
          {trainer.expertise.map((label) => (
            <span key={label.en} dir="auto" className={styles.tag}>
              {label[lang]}
            </span>
          ))}
        </span>
      ) : null}
      {paths.length > 0 ? <span className={styles.badge}>{t("trainers:ownerBadge", { paths: list })}</span> : null}
    </Card>
  );
}
