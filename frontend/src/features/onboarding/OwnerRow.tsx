/** The path's real owner (S01 step 5): portrait, name and "Curated by ..."; never an email. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import type { PathMapData } from "../roadmap-map/mapTypes";
import styles from "./SuggestionStep.module.css";

export function OwnerRow({ owner }: { owner: PathMapData["owner"] | null }) {
  const { t } = useTranslation("onboarding");
  const name = useLocalized(owner?.name ?? { ar: "", en: "" });
  if (!owner || name === "") return null;
  return (
    <div className={styles.owner}>
      <Avatar
        name={name}
        size={44}
        decorative
        portrait={owner.portrait ?? undefined}
        photoUrl={owner.photo_url}
      />
      <p className={styles.ownerText}>{t("suggestion.curated", { name })}</p>
    </div>
  );
}
