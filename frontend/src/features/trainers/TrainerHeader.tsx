/** The profile header: large portrait, owner badge, name (h1), role and experience, expertise tags and social links. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import { PageShareMenu } from "../share/ShareMenu";
import styles from "./TrainerHeader.module.css";
import type { TrainerProfileData } from "./useTrainerProfile";

export function TrainerHeader({ trainer }: { trainer: TrainerProfileData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const name = useLocalized(trainer.name);
  const role = useLocalized(trainer.role);
  const owned = new Intl.ListFormat(lang, { type: "conjunction" }).format(
    trainer.owned_paths.map((path) => path.title[lang]),
  );
  const years = trainer.years_experience;
  const number = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  const subtitle =
    years === null
      ? role
      : `${role} · ${t("trainers:profile.experience", { count: years, formatted: number.format(years) })}`;

  return (
    <section className={styles.header}>
      <div className={styles.inner}>
        <Avatar
          name={name}
          size={180}
          decorative
          portrait={trainer.portrait ?? undefined}
          photoUrl={trainer.photo_url}
        />
        <div className={styles.text}>
          {trainer.owned_paths.length > 0 ? (
            <span className={styles.badge}>
              {t("trainers:profile.ownerBadge", { paths: owned })}
            </span>
          ) : null}
          <h1 className={styles.name}>{name}</h1>
          <span className={styles.role}>{subtitle}</span>
          {trainer.expertise.length > 0 ? (
            <ul
              className={styles.tags}
              aria-label={t("trainers:profile.expertise")}
            >
              {trainer.expertise.map((label) => (
                <li key={label.en} dir="auto" className={styles.tag}>
                  {label[lang]}
                </li>
              ))}
            </ul>
          ) : null}
          {trainer.links.length > 0 ? (
            <ul
              className={styles.links}
              aria-label={t("trainers:profile.links.label")}
            >
              {trainer.links.map((link) => (
                <li key={link.kind}>
                  <a
                    className={styles.link}
                    href={link.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {t(`trainers:profile.links.${link.kind}`)}
                    <span className="visually-hidden">
                      {" "}
                      {t("trainers:profile.links.newTab", { name })}
                    </span>
                  </a>
                </li>
              ))}
            </ul>
          ) : null}
          <div className={styles.actions}>
            <PageShareMenu text={t("share:text.trainer", { name })} subject={name} />
          </div>
        </div>
      </div>
    </section>
  );
}
