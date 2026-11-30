/** One accepted contribution on the contributions page: thumb with kind chip, topic and level, title link, the owner's note, author, "accepted <when>" and the useful button. Everything is text. */
import { useTranslation } from "react-i18next";
import { useNow } from "../../clock";
import { Avatar, Card, DEPTHS, Thumb } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { Title } from "./ContributionRow";
import styles from "./ContributionCard.module.css";
import { relativeAge } from "./relativeAge";
import type { CommunityContributionData } from "./types";
import { ReportLink } from "./ReportLink";
import { UsefulButton } from "./UsefulButton";

interface ContributionCardProps {
  contribution: CommunityContributionData;
  /** The path owner's name, shown after the note. */
  ownerName: string | null;
  signedIn: boolean;
  onToggle: (on: boolean) => void;
}

export function ContributionCard({ contribution, ownerName, signedIn, onToggle }: ContributionCardProps) {
  const { t } = useTranslation("contributions");
  const { lang } = useLanguage();
  const now = useNow(60_000);
  const level = t(`design-system:depth.${DEPTHS[contribution.depth - 1] ?? DEPTHS[0]}`);
  const age = relativeAge(contribution.decided_at, now, lang);

  return (
    <Card interactive className={styles.card}>
      <div className={styles.cover}>
        <Thumb coverUrl={contribution.cover_url} height={110} decorative />
        <span className={styles.kind}>{t(`kind.${contribution.kind}`)}</span>
      </div>
      <div className={styles.body}>
        <span className={styles.where}>{t("my.where", { topic: contribution.topic.title[lang], level })}</span>
        <Title title={contribution.title} url={contribution.url} />
        {contribution.note ? (
          <span className={styles.note} dir="auto">
            {"«"}
            {contribution.note}
            {"» "}
            {ownerName ? <span className={styles.owner}>{ownerName}</span> : null}
          </span>
        ) : null}
        <div className={styles.foot}>
          <Avatar name={contribution.author_name} size={36} decorative />
          <span className={styles.author}>
            <strong dir="auto">{contribution.author_name}</strong>
            <span className={styles.when}>{age ? t("page.accepted", { age }) : t("page.acceptedNow")}</span>
          </span>
          <ReportLink contribution={contribution} signedIn={signedIn} />
          <UsefulButton contribution={contribution} signedIn={signedIn} onToggle={onToggle} />
        </div>
      </div>
    </Card>
  );
}
