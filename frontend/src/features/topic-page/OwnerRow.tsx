/** The path owner's avatar, name and role, in the step details. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import type { PathMapData } from "../roadmap-map/mapTypes";
import styles from "./TopicPage.module.css";

export function OwnerRow({ owner }: { owner: PathMapData["owner"] | null }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  if (!owner) return null;
  return (
    <div className={styles.owner}>
      <Avatar
        name={owner.name[lang]}
        size={44}
        decorative
        portrait={owner.portrait ?? undefined}
        photoUrl={owner.photo_url}
      />
      <span className={styles.ownerText}>
        <strong>{owner.name[lang]}</strong>
        <span className={styles.ownerRole}>
          {t("roadmap-map:panel.ownerRole")}
        </span>
      </span>
    </div>
  );
}
