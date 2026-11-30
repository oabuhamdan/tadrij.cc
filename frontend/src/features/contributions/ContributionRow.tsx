/** One accepted contribution: author initial, "kind by author", the title as an external link and the useful button. Everything is rendered as text. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { safeHttpsUrl } from "../roadmap-map/safeUrl";
import styles from "./ContributionRow.module.css";
import type { CommunityContributionData } from "./types";
import { ReportLink } from "./ReportLink";
import { UsefulButton } from "./UsefulButton";

interface ContributionRowProps {
  contribution: CommunityContributionData;
  signedIn: boolean;
  onToggle: (on: boolean) => void;
}

/** The title, a link only when the address passes the https check (opened in a new tab, never trusted further). */
export function Title({ title, url }: { title: string; url: string }) {
  const { t } = useTranslation("contributions");
  const href = safeHttpsUrl(url);
  if (!href) return <strong dir="auto">{title}</strong>;
  return (
    <a href={href} target="_blank" rel="noopener noreferrer nofollow ugc" className={styles.title} dir="auto">
      {title}
      <span className="visually-hidden"> {t("community.opensNewTab")}</span>
    </a>
  );
}

export function ContributionRow({ contribution, signedIn, onToggle }: ContributionRowProps) {
  const { t } = useTranslation("contributions");
  return (
    <li className={styles.row}>
      <Avatar name={contribution.author_name} size={36} decorative />
      <span className={styles.text}>
        <span className={styles.byline}>
          {t(`kind.${contribution.kind}`)} {t("community.by")} <strong dir="auto">{contribution.author_name}</strong>
        </span>
        <Title title={contribution.title} url={contribution.url} />
        <span className={styles.accepted}>{"✓ "}{t("community.accepted")}</span>
      </span>
      <UsefulButton contribution={contribution} signedIn={signedIn} onToggle={onToggle} />
      <ReportLink contribution={contribution} signedIn={signedIn} />
    </li>
  );
}
