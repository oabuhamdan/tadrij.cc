/** One of my contributions (design S06): thumb, status chip, title link, owner note, when, and what I can do next. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Avatar, Button, DEPTHS, Thumb } from "../../design-system";
import { useNow } from "../../clock";
import { useLanguage } from "../../i18n/useLanguage";
import { roadmapPath } from "../../app/shell";
import { safeHttpsUrl } from "../roadmap-map/safeUrl";
import { EditResendForm } from "./EditResendForm";
import styles from "./MyContributionRow.module.css";
import { relativeAge } from "./relativeAge";
import { chipOf, hasDefaultNote, stampOf, type MyContributionData } from "./statusGroup";

interface MyContributionRowProps {
  contribution: MyContributionData;
  /** The path owner's name for the note; null when the catalogue does not name one. */
  ownerName: string | null;
}

/** The topic's drawing: a topic that has its own drawing, else the generic web one. */
function drawingFor(topicSlug: string): string {
  return topicSlug === "javascript" ? "js" : topicSlug;
}

export function MyContributionRow({ contribution, ownerName }: MyContributionRowProps) {
  const { t } = useTranslation("contributions");
  const { lang } = useLanguage();
  const now = useNow(60_000);
  const [editing, setEditing] = useState(false);
  const chip = chipOf(contribution.status);
  const depthName = DEPTHS[contribution.depth - 1] ?? DEPTHS[0];
  const level = t(`design-system:depth.${depthName}`);
  const topic = contribution.topic.title[lang];
  const stamp = stampOf(contribution);
  const age = relativeAge(stamp.at, now, lang);
  const when = age ? t(`my.when.${stamp.verb}`, { age }) : t(`my.when.${stamp.verb}Now`);
  const note = hasDefaultNote(contribution.status, contribution.note) ? t("my.duplicateNote") : contribution.note;
  const href = safeHttpsUrl(contribution.url);
  const topicHref = `${roadmapPath(contribution.path.slug)}?topic=${contribution.topic.slug}&level=${depthName}`;

  return (
    <li className={styles.row}>
      <div className={styles.thumb}>
        <Thumb kind={drawingFor(contribution.topic.slug)} height={150} decorative />
      </div>
      <div className={styles.body}>
        <div className={styles.meta}>
          <span className={`${styles.chip} ${styles[chip]}`}>{t(`my.chip.${chip}`)}</span>
          <span className={styles.where}>{t("my.where", { topic, level })}</span>
        </div>
        {href ? (
          <a className={styles.title} href={href} target="_blank" rel="noopener noreferrer nofollow ugc" dir="auto">
            {contribution.title}
            <span className="visually-hidden"> {t("my.opensNewTab")}</span>
          </a>
        ) : (
          <strong className={styles.title} dir="auto">
            {contribution.title}
          </strong>
        )}
        {note ? (
          <div className={styles.note}>
            <Avatar name={ownerName ?? t("my.ownerFallback")} size={30} decorative />
            <span dir="auto">
              <strong>{t("my.noteBy", { owner: ownerName ?? t("my.ownerFallback") })}</strong> {note}
            </span>
          </div>
        ) : null}
        <div className={styles.footer}>
          <span className={styles.when}>{when}</span>
          {contribution.can_resend && !editing ? (
            <Button
              size="sm"
              variant="accent"
              onClick={() => {
                setEditing(true);
              }}
            >
              {t("my.resend")}
            </Button>
          ) : null}
          {chip === "accepted" ? (
            <>
              <Link to={topicHref} className={styles.topicLink}>
                {t("my.seeInTopic")}
              </Link>
              <span className={styles.useful}>{t("my.useful", { count: contribution.useful_count })}</span>
            </>
          ) : null}
        </div>
        {editing ? (
          <EditResendForm
            contribution={contribution}
            onDone={() => {
              setEditing(false);
            }}
          />
        ) : null}
      </div>
    </li>
  );
}
