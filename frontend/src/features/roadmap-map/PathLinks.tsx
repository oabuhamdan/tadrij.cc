/** The owner's community buttons of this path (Discord, Telegram, ...), opening in a new tab. First is filled in the kind's colour. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import type { PathLinkData } from "./mapTypes";
import styles from "./PathLinks.module.css";

const MONOGRAM: Record<PathLinkData["kind"], string> = {
  discord: "D",
  telegram: "T",
  whatsapp: "W",
  github: "G",
  youtube: "Y",
  link: "#",
};

function PathLink({ link, primary }: { link: PathLinkData; primary: boolean }) {
  const { t } = useTranslation();
  const label = useLocalized(link.label);
  return (
    <a
      href={link.url}
      target="_blank"
      rel="noopener noreferrer"
      className={`${styles.link} ${styles[link.kind] ?? ""} ${primary ? styles.primary : ""}`}
    >
      <span className={styles.dot} aria-hidden="true">
        {MONOGRAM[link.kind]}
      </span>
      {label}
      <span className="visually-hidden">
        {t("roadmap-map:links.opensNewTab")}
      </span>
    </a>
  );
}

export function PathLinks({ links }: { links: readonly PathLinkData[] }) {
  const { t } = useTranslation();
  if (links.length === 0) return null;
  return (
    <ul className={styles.list} aria-label={t("roadmap-map:links.label")}>
      {links.map((link, index) => (
        <li key={`${link.kind}-${link.url}`}>
          <PathLink link={link} primary={index === 0} />
        </li>
      ))}
    </ul>
  );
}
