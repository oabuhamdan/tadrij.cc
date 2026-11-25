/** The trainer card: portrait, name, and role plus the paths they own; links to their profile. */
import { Link } from "react-router";
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./SessionTrainerCard.module.css";
import type { LiveSessionDetailData } from "./useLiveSession";

export function SessionTrainerCard({
  trainer,
}: {
  trainer: LiveSessionDetailData["trainer"];
}) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const name = trainer.name[lang];
  const owned = new Intl.ListFormat(lang, { type: "conjunction" }).format(
    trainer.owner_of.map((path) => path.title[lang]),
  );
  const subtitle =
    trainer.owner_of.length > 0
      ? `${trainer.role[lang]} · ${t("live:session.trainer.ownerOf", { paths: owned })}`
      : trainer.role[lang];
  return (
    <Link to={`/trainers/${trainer.slug}`} className={styles.card}>
      <Avatar
        name={name}
        size={52}
        decorative
        portrait={trainer.portrait ?? undefined}
        photoUrl={trainer.photo_url}
      />
      <span className={styles.text}>
        <strong className={styles.name}>{name}</strong>
        <span className={styles.role}>{subtitle}</span>
      </span>
    </Link>
  );
}
